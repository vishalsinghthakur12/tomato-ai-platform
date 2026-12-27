from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from gateway.database import get_db
from gateway.auth import get_current_team
from gateway.models import (
    Team,
    RequestTrace,
    UsageRecord,
    CacheMetric
)

router = APIRouter(
    prefix="/api/observability",
    tags=["Observability"]
)

def calculate_percentile(values, percentile):
    if not values:
        return 0

    values = sorted(float(value) for value in values)

    index = int(
        (percentile / 100) * (len(values) - 1)
    )

    return round(values[index], 2)

@router.get("/summary")
def get_summary(
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    traces = db.query(RequestTrace).filter(
        RequestTrace.team_id == team.id
    )

    total_requests = traces.count()

    successful_requests = traces.filter(
        RequestTrace.status_code >= 200,
        RequestTrace.status_code < 400
    ).count()

    failed_requests = traces.filter(
        RequestTrace.status_code >= 400
    ).count()

    average_latency = db.query(
        func.avg(RequestTrace.latency_ms)
    ).filter(
        RequestTrace.team_id == team.id
    ).scalar() or 0

    latencies = [
        row[0]
            for row in db.query(RequestTrace.latency_ms).filter(
                RequestTrace.team_id == team.id
        ).all()
]

    p50_latency = calculate_percentile(latencies, 50)
    p95_latency = calculate_percentile(latencies, 95)

    total_tokens = db.query(
        func.coalesce(func.sum(RequestTrace.total_tokens), 0)
    ).filter(
        RequestTrace.team_id == team.id
    ).scalar()

    total_spend = db.query(
        func.coalesce(func.sum(UsageRecord.cost_inr), 0)
    ).filter(
        UsageRecord.team_id == team.id
    ).scalar()

    fallback_count = traces.filter(
        RequestTrace.fallback_used == True
    ).count()

    cache_hits = db.query(CacheMetric).filter(
        CacheMetric.team_id == team.id,
        CacheMetric.cache_hit == True
    ).count()

    cache_misses = db.query(CacheMetric).filter(
        CacheMetric.team_id == team.id,
        CacheMetric.cache_hit == False
    ).count()

    cache_total = cache_hits + cache_misses

    cache_hit_rate = (
        cache_hits / cache_total * 100
        if cache_total else 0
    )

    return {
        "team_id": team.id,
        "total_requests": total_requests,
        "successful_requests": successful_requests,
        "failed_requests": failed_requests,
        "average_latency_ms": round(float(average_latency), 2),
        "p50_latency_ms": p50_latency,
        "p95_latency_ms": p95_latency,
        "total_tokens": int(total_tokens or 0),
        "total_spend_inr": round(float(total_spend or 0), 6),
        "fallback_count": fallback_count,
        "cache_hits": cache_hits,
        "cache_misses": cache_misses,
        "cache_hit_rate_percent": round(cache_hit_rate, 2)
    }


@router.get("/traces")
def get_traces(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    traces = db.query(RequestTrace).filter(
        RequestTrace.team_id == team.id
    ).order_by(
        RequestTrace.created_at.desc()
    ).limit(limit).all()

    return [
        {
            "request_id": item.request_id,
            "requested_model": item.requested_model,
            "provider": item.provider,
            "actual_model": item.actual_model,
            "status_code": item.status_code,
            "prompt_tokens": item.prompt_tokens,
            "completion_tokens": item.completion_tokens,
            "total_tokens": item.total_tokens,
            "cost_inr": item.cost_inr,
            "latency_ms": item.latency_ms,
            "cache_hit": item.cache_hit,
            "fallback_used": item.fallback_used,
            "error_type": item.error_type,
            "created_at": (
                item.created_at.isoformat()
                if item.created_at else None
            )
        }
        for item in traces
    ]


@router.get("/providers")
def get_provider_statistics(
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):
    rows = db.query(
        RequestTrace.provider,
        func.count(RequestTrace.id).label("requests"),
        func.avg(RequestTrace.latency_ms).label("average_latency_ms"),
        func.sum(RequestTrace.total_tokens).label("total_tokens")
    ).filter(
        RequestTrace.team_id == team.id,
        RequestTrace.provider.isnot(None)
    ).group_by(
        RequestTrace.provider
    ).all()

    return {
        "providers": [
            {
                "provider": row.provider,
                "requests": row.requests,
                "average_latency_ms": round(
                    float(row.average_latency_ms or 0), 2
                ),
                "total_tokens": int(row.total_tokens or 0)
            }
            for row in rows
        ]
    }