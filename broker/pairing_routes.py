from datetime import datetime, timedelta, timezone
import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, Pairing, Connector
from .auth import hash_token
from .dependencies import get_current_user
from .schemas import (
    PairingCodeResponse,
    PairingClaimRequest,
    PairingClaimResponse
)
from .dependencies import get_current_connector

from .schemas import (
    PairingCodeResponse,
    PairingClaimRequest,
    PairingClaimResponse,
    ConnectorDatabaseRequest
)


router = APIRouter(
    prefix="/pairing",
    tags=["Device Pairing"]
)


@router.post("/create", response_model=PairingCodeResponse)
def create_pairing_code(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Generate a secure random pairing code
    pairing_code = secrets.token_urlsafe(9)

    # Store only the hashed pairing code
    code_hash = hash_token(pairing_code)

    # Code expires after 10 minutes
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    pairing = Pairing(
        user_id=current_user.id,
        code_hash=code_hash,
        expires_at=expires_at,
        used=False
    )

    db.add(pairing)
    db.commit()

    return PairingCodeResponse(
        message="Pairing code generated successfully.",
        pairing_code=pairing_code,
        expires_in_seconds=600
    )

@router.get("/connections")
def get_user_connections(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    connectors = db.query(Connector).filter(
        Connector.user_id == current_user.id
    ).order_by(
        Connector.created_at.desc()
    ).all()

    return {
        "connections": [
            {
              "connection_id": connector.connection_id,
              "database_name": connector.database_name,
              "created_at": connector.created_at,
              "last_seen": connector.last_seen
            }
            for connector in connectors
        ]
    }

@router.post("/claim", response_model=PairingClaimResponse)
def claim_pairing_code(
    data: PairingClaimRequest,
    db: Session = Depends(get_db)
):

    # Hash the received pairing code
    code_hash = hash_token(data.pairing_code)

    # Find the pairing code
    pairing = db.query(Pairing).filter(
        Pairing.code_hash == code_hash
    ).with_for_update().first()

    if not pairing:
        raise HTTPException(
            status_code=401,
            detail="Invalid pairing code."
        )

    # Check whether code was already used
    if pairing.used:
        raise HTTPException(
            status_code=409,
            detail="Pairing code has already been used."
        )

    # Check expiry
    expires_at = pairing.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=401,
            detail="Pairing code has expired."
        )

    # Generate connector credentials
    connection_id = secrets.token_urlsafe(16)
    connector_token = secrets.token_urlsafe(32)

    # Register connector under the pairing owner's account
    connector = Connector(
        user_id=pairing.user_id,
        connection_id=connection_id,
        token_hash=hash_token(connector_token)
    )

    # Mark pairing code as used
    pairing.used = True

    try:
        db.add(connector)
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to register connector."
        )

    return PairingClaimResponse(
        message="Connector registered successfully.",
        connection_id=connection_id,
        connector_token=connector_token
    )

@router.get("/connector/me")
def get_connector_profile(
    connector: Connector = Depends(get_current_connector)
):
    return {
        "connection_id": connector.connection_id,
        "user_id": connector.user_id,
        "status": "authenticated"
    }

@router.post("/connector/database")
def update_connector_database(
    data: ConnectorDatabaseRequest,
    connector: Connector = Depends(get_current_connector),
    db: Session = Depends(get_db)
):

    connector.database_name = data.database_name

    try:
        db.commit()
        db.refresh(connector)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save database name."
        )

    return {
        "message": "Database name saved successfully.",
        "database_name": connector.database_name
    }