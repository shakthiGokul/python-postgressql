from pydantic import BaseModel, Field
from datetime import datetime


class SignupRequest(BaseModel):
    customer_id: int
    user_name: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    # No min lengths here: a too-short login should get the same 401 as any other bad login
    user_name: str = Field(max_length=100)
    password: str = Field(max_length=128)


class AuthSignupResponse(BaseModel):
    status: str


# TODO: switch to access_token + expiry_time once JWT tokens are built
class AuthLoginResponse(BaseModel):
    access_token: str
    token_type: str
    expiry: datetime
