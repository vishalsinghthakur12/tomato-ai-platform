from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    JSON,
    ForeignKey
)

from gateway.database import Base


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False)

    # Store only a hash of the API key.
    # Never store the actual secret key.
    api_key_hash = Column(
        String(64),
        unique=True,
        nullable=False,
        index=True
    )

    rpm = Column(Integer, default=60, nullable=False)

    budget_inr = Column(Float, default=100.0, nullable=False)

    spent_inr = Column(Float, default=0.0, nullable=False)

    blocked_topics = Column(
        JSON,
        default=list,
        nullable=False
    )

    routing_policy = Column(
        String(30),
        default="cheapest",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

class UsageRecord(Base):
    __tablename__ = "usage_records"

    id = Column(Integer, primary_key=True, index=True)

    team_id = Column(
        Integer,
        ForeignKey("teams.id"),
        nullable=False,
        index=True
    )

    provider = Column(String(50), nullable=False)

    model = Column(String(100), nullable=False)

    prompt_tokens = Column(Integer, default=0)

    completion_tokens = Column(Integer, default=0)

    total_tokens = Column(Integer, default=0)

    cost_inr = Column(Float, default=0.0)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )


class RateLimitEvent(Base):
    __tablename__ = "rate_limit_events"

    id = Column(Integer, primary_key=True, index=True)

    team_id = Column(
        Integer,
        ForeignKey("teams.id"),
        nullable=False,
        index=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )

class SemanticCache(Base):
    __tablename__ = "semantic_cache"

    id = Column(Integer, primary_key=True, index=True)

    team_id = Column(
        Integer,
        ForeignKey("teams.id"),
        nullable=False,
        index=True
    )

    question = Column(String, nullable=False)

    answer = Column(String, nullable=False)

    embedding = Column(JSON, nullable=False)

    provider = Column(String(50), nullable=False)

    model = Column(String(100), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )

class CacheMetric(Base):
    __tablename__ = "cache_metrics"

    id = Column(Integer, primary_key=True, index=True)

    team_id = Column(
        Integer,
        ForeignKey("teams.id"),
        nullable=False,
        index=True
    )

    cache_hit = Column(Integer, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )