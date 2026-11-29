from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from server.models.customers_model import AccountStatus

class CreateCustomerRequest(BaseModel):
    first_name: str = Field(min_length= 1 , max_length = 100)
    last_name : str = Field(min_length=1, max_length= 100)
    email_id: EmailStr
    mobile_number: str | None = Field (default= None , max_length=20)

class UpdateCustomer(CreateCustomerRequest):
    pass

class CreateOrUpdateCustomerResponse(BaseModel):
    first_name: str 
    last_name : str
    email_id: EmailStr
    mobile_number: str | None
    account_status: AccountStatus