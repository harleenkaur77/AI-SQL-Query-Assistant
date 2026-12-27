from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from .dependencies import get_current_user
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from .database import get_db
from .models import User, UserSession, LoginActivity
from .auth import (
    hash_password,
    verify_password,
    generate_session_token,
    hash_token
)
from .schemas import SignupRequest, LoginRequest, AuthResponse


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=AuthResponse)
def signup(data: SignupRequest, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(
        (User.email == data.email) |
        (User.username == data.username)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email or username already registered."
        )

    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password)
    )

    try:
        db.add(user)
        db.flush()

        token = generate_session_token()

        user_session = UserSession(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=datetime.now(timezone.utc) + timedelta(days=7)
        )

        db.add(user_session)
        db.commit()

        return AuthResponse(
            message="Account created successfully.",
            session_token=token,
            username=user.username
        )

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email or username already registered."
        )

@router.post("/login", response_model=AuthResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):

    email = data.email.lower().strip()

    user = db.query(User).filter(
        User.email == email
    ).first()

    # Failed login tracking
    if not user or not verify_password(
        data.password,
        user.password_hash
    ):

        activity = LoginActivity(
            user_id=user.id if user else None,
            email=email,
            status="failed"
        )

        db.add(activity)
        db.commit()

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    # Generate session
    token = generate_session_token()

    user_session = UserSession(
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(days=7)
    )

    # Successful login tracking
    activity = LoginActivity(
        user_id=user.id,
        email=email,
        status="success"
    )

    db.add(user_session)
    db.flush()

    activity.session_id = user_session.id

    db.add(activity)
    db.commit()

    return AuthResponse(
        message="Login successful.",
        session_token=token,
        username=user.username
    )

@router.get("/me")
def get_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email
    }