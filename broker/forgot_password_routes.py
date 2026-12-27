import secrets
import hashlib
import hmac

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, PasswordResetOTP, UserSession
from .schemas import (
    ForgotPasswordRequest,
    VerifyOTPRequest,
    ResetPasswordRequest
)
from .auth import hash_password
from .email_services import send_otp_email


router = APIRouter(prefix="/auth", tags=["Password Recovery"])


def hash_otp(otp):
    return hashlib.sha256(otp.encode()).hexdigest()


def get_valid_otp(db, email):
    user = db.query(User).filter(
        User.email == email.lower().strip()
    ).first()

    if not user:
        return None, None

    otp_record = db.query(PasswordResetOTP).filter(
        PasswordResetOTP.user_id == user.id,
        PasswordResetOTP.used == False
    ).order_by(
        PasswordResetOTP.created_at.desc()
    ).first()

    if not otp_record:
        return user, None

    expiry = otp_record.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if expiry <= datetime.now(timezone.utc):
        return user, None

    return user, otp_record


@router.post("/forgot-password")
def forgot_password(
    data: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    email = data.email.lower().strip()

    user = db.query(User).filter(User.email == email).first()

    if not user:
        return {
            "message": "If the account exists, an OTP will be sent."
        }

    # Enforce 60-second OTP resend cooldown
    latest_otp = db.query(PasswordResetOTP).filter(
        PasswordResetOTP.user_id == user.id
    ).order_by(
        PasswordResetOTP.created_at.desc()
    ).first()

    if latest_otp:
        created_time = latest_otp.created_at

        if created_time.tzinfo is None:
            created_time = created_time.replace(tzinfo=timezone.utc)

        elapsed = datetime.now(timezone.utc) - created_time

        if elapsed < timedelta(seconds=60):
            remaining = 60 - int(elapsed.total_seconds())

            raise HTTPException(
                status_code=429,
                detail=f"Please wait {remaining} seconds before requesting another OTP."
            )

    # Invalidate previous OTPs

    # Invalidate previous OTPs
    old_otps = db.query(PasswordResetOTP).filter(
        PasswordResetOTP.user_id == user.id,
        PasswordResetOTP.used == False
    ).all()

    for old_otp in old_otps:
        old_otp.used = True

    otp = str(secrets.randbelow(900000) + 100000)

    otp_record = PasswordResetOTP(
        user_id=user.id,
        otp_hash=hash_otp(otp),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5)
    )

    db.add(otp_record)
    db.commit()

    if not send_otp_email(email, otp):
        otp_record.used = True
        db.commit()
        raise HTTPException(
            status_code=500,
            detail="Unable to send OTP email. Please try again."
        )

    return {
        "message": "If the account exists, an OTP will be sent."
    }


@router.post("/verify-otp")
def verify_otp(
    data: VerifyOTPRequest,
    db: Session = Depends(get_db)
):
    user, otp_record = get_valid_otp(db, data.email)

    if not otp_record:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OTP."
        )

    if otp_record.verified_at is not None:
        return {"message": "OTP already verified successfully."}

    if otp_record.attempts >= 5:
        otp_record.used = True
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Too many attempts. Request a new OTP."
        )

    otp_record.attempts += 1

    if not hmac.compare_digest(
        otp_record.otp_hash,
        hash_otp(data.otp.strip())
    ):
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OTP."
        )

    otp_record.verified_at = datetime.now(timezone.utc)
    db.commit()

    return {"message": "OTP verified successfully."}


@router.post("/reset-password")
def reset_password(
    data: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    if len(data.new_password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must contain at least 8 characters."
        )

    user, otp_record = get_valid_otp(db, data.email)

    if not otp_record:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OTP."
        )

    # OTP must be verified before password reset
    if otp_record.verified_at is None:
        raise HTTPException(
            status_code=403,
            detail="Please verify your OTP first."
        )

    # Verification must be recent (within 10 minutes)
    verified_time = otp_record.verified_at

    if verified_time.tzinfo is None:
        verified_time = verified_time.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) - verified_time > timedelta(minutes=10):
        otp_record.used = True
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="OTP verification expired. Request a new OTP."
        )

    # Verify OTP matches the verified record
    if not hmac.compare_digest(
        otp_record.otp_hash,
        hash_otp(data.otp.strip())
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid OTP."
        )

    user.password_hash = hash_password(data.new_password)
    otp_record.used = True

    # Revoke all active sessions after password reset
    sessions = db.query(UserSession).filter(
        UserSession.user_id == user.id,
        UserSession.revoked == False
    ).all()

    for session in sessions:
        session.revoked = True

    db.commit()

    return {
        "message": "Password reset successfully. Please login again."
    }