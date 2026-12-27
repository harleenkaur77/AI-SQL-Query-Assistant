from pydantic import BaseModel, Field, field_validator

class ForgotPasswordRequest(BaseModel):
    email: str


class VerifyOTPRequest(BaseModel):
    email: str
    otp: str


class ResetPasswordRequest(BaseModel):
    email: str
    otp: str
    new_password: str

class SignupRequest(BaseModel):

    username: str = Field(min_length=3, max_length=100)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("username", "email")
    @classmethod
    def clean_input(cls, value):
        return value.strip()

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("Enter a valid email address.")

        return value.lower()


class LoginRequest(BaseModel):

    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=12, max_length=128)


class AuthResponse(BaseModel):

    message: str
    session_token: str
    username: str


class LogoutResponse(BaseModel):

    message: str

class PairingCodeResponse(BaseModel):

    message: str
    pairing_code: str
    expires_in_seconds: int

class PairingClaimRequest(BaseModel):

    pairing_code: str = Field(min_length=8, max_length=100)


class PairingClaimResponse(BaseModel):

    message: str
    connection_id: str
    connector_token: str

class QuerySubmitRequest(BaseModel):

    connection_id: str = Field(min_length=10, max_length=100)
    query: str = Field(min_length=1, max_length=10000)


class QuerySubmitResponse(BaseModel):

    message: str
    query_id: str
    status: str


class ConnectorQueryResponse(BaseModel):

    query_id: str
    query: str
    status: str


class QueryResultRequest(BaseModel):

    status: str
    result: dict | list | None = None
    error: str | None = None

class ConnectorDatabaseRequest(BaseModel):

    database_name: str = Field(min_length=1, max_length=255)

    @field_validator("database_name")
    @classmethod
    def clean_database_name(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Database name cannot be empty.")

        return value