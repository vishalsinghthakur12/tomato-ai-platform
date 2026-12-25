from datetime import datetime, timezone, timedelta

import numpy as np
from sqlalchemy.orm import Session

from gateway.models import SemanticCache
from gateway.embeddings import create_embedding


# A higher threshold means we demand closer meaning.
SIMILARITY_THRESHOLD = 0.92

# Cached answers expire after one hour.
CACHE_TTL_MINUTES = 60


def cosine_similarity(vector_a, vector_b):
    a = np.array(vector_a, dtype=float)
    b = np.array(vector_b, dtype=float)

    if a.shape != b.shape:
        return 0.0

    denominator = np.linalg.norm(a) * np.linalg.norm(b)

    if denominator == 0:
        return 0.0

    return float(np.dot(a, b) / denominator)


def find_cached_answer(
    db: Session,
    team_id: int,
    question: str
):
    query_embedding = create_embedding(question)

    expiry_time = datetime.now(timezone.utc) - timedelta(
        minutes=CACHE_TTL_MINUTES
    )

    cached_items = (
        db.query(SemanticCache)
        .filter(
            SemanticCache.team_id == team_id,
            SemanticCache.created_at >= expiry_time
        )
        .all()
    )

    best_match = None
    best_score = 0.0

    for item in cached_items:
        score = cosine_similarity(
            query_embedding,
            item.embedding
        )

        if score > best_score:
            best_score = score
            best_match = item

    if best_match and best_score >= SIMILARITY_THRESHOLD:
        return {
            "answer": best_match.answer,
            "provider": best_match.provider,
            "model": best_match.model,
            "similarity": best_score
        }

    return None


def save_cached_answer(
    db: Session,
    team_id: int,
    question: str,
    answer: str,
    provider: str,
    model: str
):
    question_embedding = create_embedding(question)

    entry = SemanticCache(
        team_id=team_id,
        question=question,
        answer=answer,
        embedding=question_embedding,
        provider=provider,
        model=model
    )

    db.add(entry)
    db.commit()

    return entry

from gateway.models import CacheMetric


def record_cache_metric(db, team_id, cache_hit):
    metric = CacheMetric(
        team_id=team_id,
        cache_hit=1 if cache_hit else 0
    )

    db.add(metric)
    db.commit()


def get_cache_hit_rate(db, team_id):
    total = (
        db.query(CacheMetric)
        .filter(CacheMetric.team_id == team_id)
        .count()
    )

    if total == 0:
        return 0.0

    hits = (
        db.query(CacheMetric)
        .filter(
            CacheMetric.team_id == team_id,
            CacheMetric.cache_hit == 1
        )
        .count()
    )

    return round((hits / total) * 100, 2)