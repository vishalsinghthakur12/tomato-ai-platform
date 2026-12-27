from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from gateway.database import get_db
from gateway.auth import get_current_team
from gateway.models import (
    Team,
    PromptTemplate,
    PromptVersion
)

router = APIRouter(
    prefix="/api/prompts",
    tags=["Prompt Registry"]
)


# Request body for creating a prompt.
class PromptCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    content: str = Field(min_length=1)
    variables: list[str] = Field(default_factory=list)


# Request body for creating a new version.
class PromptVersionRequest(BaseModel):
    content: str = Field(min_length=1)
    variables: list[str] = Field(default_factory=list)


# Request body for rendering a prompt.
class PromptRenderRequest(BaseModel):
    values: dict = Field(default_factory=dict)


@router.post("")
def create_prompt(
    request: PromptCreateRequest,
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    existing = db.query(PromptTemplate).filter(
        PromptTemplate.team_id == team.id,
        PromptTemplate.name == request.name
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="A prompt with this name already exists."
        )

    prompt = PromptTemplate(
        team_id=team.id,
        name=request.name,
        description=request.description
    )

    db.add(prompt)
    db.flush()

    version = PromptVersion(
        prompt_id=prompt.id,
        version_number=1,
        content=request.content,
        variables=request.variables
    )

    db.add(version)
    db.flush()

    prompt.active_version_id = version.id

    db.commit()

    return {
        "message": "Prompt created successfully.",
        "prompt_id": prompt.id,
        "name": prompt.name,
        "active_version": 1
    }


@router.post("/{prompt_id}/versions")
def create_prompt_version(
    prompt_id: int,
    request: PromptVersionRequest,
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    prompt = db.query(PromptTemplate).filter(
        PromptTemplate.id == prompt_id,
        PromptTemplate.team_id == team.id
    ).first()

    if not prompt:
        raise HTTPException(
            status_code=404,
            detail="Prompt not found."
        )

    latest = (
        db.query(PromptVersion)
        .filter(PromptVersion.prompt_id == prompt_id)
        .order_by(PromptVersion.version_number.desc())
        .first()
    )

    next_version = latest.version_number + 1

    version = PromptVersion(
        prompt_id=prompt_id,
        version_number=next_version,
        content=request.content,
        variables=request.variables
    )

    db.add(version)
    db.commit()

    return {
        "message": "New prompt version created.",
        "prompt_id": prompt_id,
        "version": next_version,
        "active_version": (
            db.query(PromptVersion)
            .filter(PromptVersion.id == prompt.active_version_id)
            .first()
            .version_number
            if prompt.active_version_id
            else None
        )
    }


@router.get("")
def list_prompts(
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    prompts = db.query(PromptTemplate).filter(
        PromptTemplate.team_id == team.id
    ).all()

    results = []

    for prompt in prompts:
        active = db.query(PromptVersion).filter(
            PromptVersion.id == prompt.active_version_id
        ).first()

        results.append({
            "prompt_id": prompt.id,
            "name": prompt.name,
            "description": prompt.description,
            "active_version": (
                active.version_number if active else None
            )
        })

    return {"prompts": results}


@router.get("/{prompt_id}/versions")
def list_prompt_versions(
    prompt_id: int,
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    prompt = db.query(PromptTemplate).filter(
        PromptTemplate.id == prompt_id,
        PromptTemplate.team_id == team.id
    ).first()

    if not prompt:
        raise HTTPException(
            status_code=404,
            detail="Prompt not found."
        )

    versions = (
        db.query(PromptVersion)
        .filter(PromptVersion.prompt_id == prompt_id)
        .order_by(PromptVersion.version_number.asc())
        .all()
    )

    return {
        "prompt_id": prompt_id,
        "versions": [
            {
                "version": version.version_number,
                "content": version.content,
                "variables": version.variables,
                "active": version.id == prompt.active_version_id
            }
            for version in versions
        ]
    }


@router.post("/{prompt_id}/activate/{version_number}")
def activate_prompt_version(
    prompt_id: int,
    version_number: int,
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    prompt = db.query(PromptTemplate).filter(
        PromptTemplate.id == prompt_id,
        PromptTemplate.team_id == team.id
    ).first()

    if not prompt:
        raise HTTPException(
            status_code=404,
            detail="Prompt not found."
        )

    version = db.query(PromptVersion).filter(
        PromptVersion.prompt_id == prompt_id,
        PromptVersion.version_number == version_number
    ).first()

    if not version:
        raise HTTPException(
            status_code=404,
            detail="Prompt version not found."
        )

    prompt.active_version_id = version.id
    db.commit()

    return {
        "message": "Prompt version activated.",
        "prompt_id": prompt_id,
        "active_version": version_number
    }


@router.post("/{prompt_id}/render")
def render_prompt(
    prompt_id: int,
    request: PromptRenderRequest,
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    prompt = db.query(PromptTemplate).filter(
        PromptTemplate.id == prompt_id,
        PromptTemplate.team_id == team.id
    ).first()

    if not prompt or not prompt.active_version_id:
        raise HTTPException(
            status_code=404,
            detail="Active prompt not found."
        )

    version = db.query(PromptVersion).filter(
        PromptVersion.id == prompt.active_version_id
    ).first()

    if not version:
        raise HTTPException(
            status_code=404,
            detail="Active prompt version not found."
        )

    required_variables = version.variables or []

    missing = [
        variable
        for variable in required_variables
        if variable not in request.values
    ]

    if missing:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Missing prompt variables.",
                "missing_variables": missing
            }
        )

    rendered = version.content

    for variable in required_variables:
        rendered = rendered.replace(
            "{{" + variable + "}}",
            str(request.values[variable])
        )

    return {
        "prompt_id": prompt_id,
        "version": version.version_number,
        "rendered_prompt": rendered
    }