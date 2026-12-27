import json
import time
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from gateway.database import get_db
from gateway.auth import get_current_team
from gateway.models import Team, PromptTemplate, PromptVersion
from gateway.providers.gemini import generate_response as ask_gemini
from gateway.providers.groq import generate_response as ask_groq
from gateway.limits import check_team_limits
from gateway.usage import save_usage


router = APIRouter(
    prefix="/api/eval",
    tags=["AI Evaluation"]
)

PROVIDERS = {
    "gemini": ask_gemini,
    "groq": ask_groq
}

DATASET_PATH = (
    Path(__file__).resolve().parent.parent
    / "datasets"
    / "evaluation.json"
)


class EvaluationRequest(BaseModel):
    prompt_id: int
    versions: list[int] = Field(min_length=1)
    providers: list[str] = Field(min_length=1)
    max_tokens: int = Field(default=300, gt=0, le=2000)


def calculate_keyword_score(answer, expected_keywords):
    """
    Simple baseline metric:
    percentage of expected keywords found in the answer.
    """

    answer = answer.lower()

    if not expected_keywords:
        return 0.0

    matched = sum(
        1 for keyword in expected_keywords
        if keyword.lower() in answer
    )

    return round(matched / len(expected_keywords) * 100, 2)


def load_evaluation_dataset():
    if not DATASET_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail="Evaluation dataset file not found."
        )

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


@router.post("/run")
def run_evaluation(
    request: EvaluationRequest,
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    # Validate providers.
    selected_providers = list(dict.fromkeys(request.providers))

    for provider in selected_providers:
        if provider not in PROVIDERS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported provider: {provider}"
            )

    selected_versions = list(dict.fromkeys(request.versions))

    # Find this team's prompt.
    prompt = db.query(PromptTemplate).filter(
        PromptTemplate.id == request.prompt_id,
        PromptTemplate.team_id == team.id
    ).first()

    if not prompt:
        raise HTTPException(
            status_code=404,
            detail="Prompt not found."
        )

    versions = (
        db.query(PromptVersion)
        .filter(
            PromptVersion.prompt_id == prompt.id,
            PromptVersion.version_number.in_(selected_versions)
        )
        .all()
    )

    versions_by_number = {
        version.version_number: version
        for version in versions
    }

    missing_versions = [
        number for number in selected_versions
        if number not in versions_by_number
    ]

    if missing_versions:
        raise HTTPException(
            status_code=404,
            detail={
                "message": "One or more prompt versions were not found.",
                "missing_versions": missing_versions
            }
        )

    dataset = load_evaluation_dataset()

    results = []

    for version_number in selected_versions:
        version = versions_by_number[version_number]

        # This first evaluation dataset supplies the question
        # separately, so the prompt must not require other variables.
        unsupported_variables = [
            variable for variable in (version.variables or [])
            if variable != "question"
        ]

        if unsupported_variables:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Evaluation prompt has variables not supplied by the dataset.",
                    "variables": unsupported_variables
                }
            )

        for provider in selected_providers:
            provider_function = PROVIDERS[provider]

            total_latency = 0.0
            total_score = 0.0
            total_cost = 0.0
            successful_questions = 0
            question_results = []

            for item in dataset:
                check_team_limits(db, team)

                question = item["question"]

                system_prompt = version.content.replace(
                    "{{question}}",
                    question
                )

                messages = [
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": question
                    }
                ]

                start_time = time.perf_counter()

                try:
                    result = provider_function(
                        messages=messages,
                        max_tokens=request.max_tokens
                    )

                    latency_ms = round(
                        (time.perf_counter() - start_time) * 1000,
                        2
                    )

                    score = calculate_keyword_score(
                        result["content"],
                        item["expected_keywords"]
                    )

                    cost = save_usage(
                        db=db,
                        team=team,
                        result=result
                    )

                    total_latency += latency_ms
                    total_score += score
                    total_cost += cost
                    successful_questions += 1

                    question_results.append({
                        "question_id": item["id"],
                        "latency_ms": latency_ms,
                        "keyword_score": score,
                        "answer": result["content"]
                    })

                except Exception as error:
                    question_results.append({
                        "question_id": item["id"],
                        "error": type(error).__name__
                    })

            results.append({
                "provider": provider,
                "prompt_version": version_number,
                "successful_questions": successful_questions,
                "total_questions": len(dataset),
                "average_keyword_score": (
                    round(total_score / successful_questions, 2)
                    if successful_questions else None
                ),
                "average_latency_ms": (
                    round(total_latency / successful_questions, 2)
                    if successful_questions else None
                ),
                "total_cost_inr": round(total_cost, 6),
                "question_results": question_results
            })

    return {
        "prompt_id": prompt.id,
        "prompt_name": prompt.name,
        "results": results
    }