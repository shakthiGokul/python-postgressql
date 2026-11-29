from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from server.db.session import get_session
from server.models.customers_model import Customers
from server.schemas.customers_schema import CreateCustomerRequest, CreateOrUpdateCustomerResponse

router = APIRouter(prefix='/customers' , tags=["customers"])

SessionDep = Annotated[Session , Depends(get_session)]



@router.post("/create" , response_model= CreateOrUpdateCustomerResponse , status_code=status.HTTP_201_CREATED) 
def create_customer(data: CreateCustomerRequest , session: SessionDep):
    customer = Customers(**data.model_dump()) 
    session.add(customer)
    session.refresh(customer)
    return customer     

@router.get("" , response_model=list[CreateOrUpdateCustomerResponse], status_code= status.HTTP_200_OK)
def get_customers(session: SessionDep, skip: int = 0, limit: int = 50):
    query= select(Customers).order_by(Customers.customer_id).offset(skip).limit(limit)
    return session.scalars(query).all()
    