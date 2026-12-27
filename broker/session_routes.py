from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, UserSession
from .auth import hash_token
from .dependencies import get_current_user
from .schemas import LogoutResponse
from datetime import datetime, timezone

from .models import User, UserSession, LoginActivity

router = APIRouter(prefix="/auth", tags=["Authentication"])

security = HTTPBearer()


@router.post("/logout", response_model=LogoutResponse)
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    token_hash = hash_token(credentials.credentials)

    user_session = db.query(UserSession).filter(
        UserSession.token_hash == token_hash,
        UserSession.user_id == current_user.id
    ).first()

    if user_session:

        user_session.revoked = True

        activity = db.query(LoginActivity).filter(
            LoginActivity.session_id == user_session.id,
            LoginActivity.status == "success"
        ).first()

        if activity:
            activity.logout_time = datetime.now(timezone.utc)

        db.commit()

    return LogoutResponse(
        message="Logged out successfully."
    )