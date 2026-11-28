from datetime import datetime

from pydantic import BaseModel, Field

from server.models.auth_model import AccountStatus


class CreateCustomerRequest(BaseModel):
    customer_id: int
    user_name: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    account_status: AccountStatus = AccountStatus.ACTIVE


class AuthResponse(BaseModel):
    access_token: str
    expiry_time: datetime
