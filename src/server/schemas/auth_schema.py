from datetime import datetime

from pydantic import BaseModel, Field 


class CreateCustomerRequest(BaseModel):
    user_name: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class AuthSignupResponse(BaseModel):
    status: str

class AuthLoginResponse(BaseModel):
    access_token: str
    expiry_time: datetime

class CustomerLoginRequest(CreateCustomerRequest):
    pass