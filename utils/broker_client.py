import os
import requests
from dotenv import load_dotenv
from pathlib import Path

# Load project environment variables
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

try:
    import streamlit as st
    BROKER_URL = st.secrets.get(
        "BROKER_URL",
        os.getenv("BROKER_URL", "http://127.0.0.1:8000")
    ).rstrip("/")
except Exception:
    BROKER_URL = os.getenv(
        "BROKER_URL",
        "http://127.0.0.1:8000"
    ).rstrip("/")


def broker_request(method, endpoint, token=None, data=None):

    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.request(
            method=method,
            url=f"{BROKER_URL}{endpoint}",
            headers=headers,
            json=data,
            timeout=15
        )

        try:
            result = response.json()
        except ValueError:
            result = {}

        if not response.ok:
            message = result.get(
                "detail",
                "Something went wrong with the broker."
            )
            raise Exception(message)

        return result

    except requests.RequestException as error:
        raise Exception(f"Broker connection failed: {error}")


# USER AUTHENTICATION

def signup_user(username, email, password):

    return broker_request(
        "POST",
        "/auth/signup",
        data={
            "username": username,
            "email": email,
            "password": password
        }
    )


def login_user(email, password):

    return broker_request(
        "POST",
        "/auth/login",
        data={
            "email": email,
            "password": password
        }
    )


def get_user_profile(token):

    return broker_request(
        "GET",
        "/auth/me",
        token=token
    )


def logout_user(token):

    return broker_request(
        "POST",
        "/auth/logout",
        token=token
    )


# CONNECTOR PAIRING

def create_pairing(token):

    return broker_request(
        "POST",
        "/pairing/create",
        token=token
    )

def get_connector_status(token):

    return broker_request(
        "GET",
        "/pairing/connector/me",
        token=token
    )

# QUERY OPERATIONS

def submit_query(token, connection_id, query):

    return broker_request(
        "POST",
        "/queries/submit",
        token=token,
        data={
            "connection_id": connection_id,
            "query": query
        }
    )


def get_query_status(token, query_id):

    return broker_request(
        "GET",
        f"/queries/{query_id}/status",
        token=token
    )

def get_user_connections(token):
    return broker_request(
        "GET",
        "/pairing/connections",
        token=token
    )

# =====================================================
# FORGOT PASSWORD OPERATIONS
# =====================================================

def request_password_otp(email):

    return broker_request(
        "POST",
        "/auth/forgot-password",
        data={
            "email": email
        }
    )


def verify_password_otp(email, otp):

    return broker_request(
        "POST",
        "/auth/verify-otp",
        data={
            "email": email,
            "otp": otp
        }
    )


def reset_user_password(email, otp, new_password):

    return broker_request(
        "POST",
        "/auth/reset-password",
        data={
            "email": email,
            "otp": otp,
            "new_password": new_password
        }
    )

# =====================================================
# ADMIN DASHBOARD API
# =====================================================

def get_admin_overview(token):
    return broker_request(
        "GET",
        "/admin/overview",
        token=token
    )


def get_admin_users(token):
    return broker_request(
        "GET",
        "/admin/users",
        token=token
    )


def get_admin_login_activities(token):
    return broker_request(
        "GET",
        "/admin/login-activities",
        token=token
    )