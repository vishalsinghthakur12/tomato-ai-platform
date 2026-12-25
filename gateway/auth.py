import hashlib

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from gateway.database import get_db
from gateway.models import Team


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()


def get_current_team(
    x_api_key: str | None = Header(
        default=None,
        alias="X-API-Key"
    ),
    db: Session = Depends(get_db)
):

    if not x_api_key:
        raise HTTPException(
            status_code=401,
            detail="Missing X-API-Key header"
        )

    hashed_key = hash_api_key(x_api_key)

    team = (
        db.query(Team)
        .filter(Team.api_key_hash == hashed_key)
        .first()
    )

    if not team:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )

    return team