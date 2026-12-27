from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from .database import get_db
from .dependencies import get_admin_user
from .models import User, UserSession, LoginActivity


router = APIRouter(
    prefix="/admin",
    tags=["Admin Dashboard"]
)


# ADMIN OVERVIEW
@router.get("/overview")
def admin_overview(
    db: Session = Depends(get_db),
    admin=Depends(get_admin_user)
):

    total_users = db.query(func.count(User.id)).scalar()

    successful_logins = db.query(
        func.count(LoginActivity.id)
    ).filter(
        LoginActivity.status == "success"
    ).scalar()

    failed_logins = db.query(
        func.count(LoginActivity.id)
    ).filter(
        LoginActivity.status == "failed"
    ).scalar()

    active_sessions = db.query(
        func.count(UserSession.id)
    ).filter(
        UserSession.revoked == False,
        UserSession.expires_at > datetime.now(timezone.utc)
    ).scalar()

    return {
        "total_users": total_users,
        "successful_logins": successful_logins,
        "failed_logins": failed_logins,
        "active_sessions": active_sessions
    }


# REGISTERED USERS
@router.get("/users")
def get_all_users(
    db: Session = Depends(get_db),
    admin=Depends(get_admin_user)
):

    users = db.query(User).order_by(
        desc(User.created_at)
    ).all()

    return [
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "created_at": user.created_at
        }
        for user in users
    ]


# LOGIN ACTIVITY
@router.get("/login-activities")
def get_login_activities(
    db: Session = Depends(get_db),
    admin=Depends(get_admin_user)
):

    activities = db.query(LoginActivity).order_by(
        desc(LoginActivity.created_at)
    ).limit(200).all()

    return [
        {
            "id": activity.id,
            "user_id": activity.user_id,
            "email": activity.email,
            "status": activity.status,
            "login_time": activity.created_at,
            "logout_time": activity.logout_time
        }
        for activity in activities
    ]