import os
from datetime import datetime, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, UserSession, Connector
from .auth import hash_token


security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):

    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Please log in to continue."
        )

    token = credentials.credentials
    token_hash = hash_token(token)

    user_session = db.query(UserSession).filter(
        UserSession.token_hash == token_hash,
        UserSession.revoked == False
    ).first()

    if not user_session:
        raise HTTPException(
            status_code=401,
            detail="Invalid or revoked session."
        )

    expires_at = user_session.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=401,
            detail="Session expired. Please log in again."
        )

    user = db.query(User).filter(
        User.id == user_session.user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User account not found."
        )

    return user

from fastapi import Header


def get_current_connector(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    connection_id: str = Header(..., alias="X-Connection-ID"),
    db: Session = Depends(get_db)
):

    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Connector authentication required."
        )

    connector = db.query(Connector).filter(
        Connector.connection_id == connection_id,
        Connector.token_hash == hash_token(credentials.credentials)
    ).first()

    if not connector:
        raise HTTPException(
            status_code=401,
            detail="Invalid connector credentials."
        )

    return connector

def get_admin_user(
    current_user: User = Depends(get_current_user)
):

    admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()

    if not admin_email:
        raise HTTPException(
            status_code=500,
            detail="Admin email is not configured."
        )

    if current_user.email.lower() != admin_email:
        raise HTTPException(
            status_code=403,
            detail="Admin access denied."
        )

    return current_user