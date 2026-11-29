from typing import Annotated

from pwdlib import PasswordHash

from fastapi import APIRouter , Depends , HTTPException , status
from sqlalchemy.orm import Session
from server.db.session import get_session
from server.schemas.auth_schema import AuthSignupResponse , CreateCustomerRequest , AuthLoginResponse , CustomerLoginRequest
from server.models.auth_model import Auth

router = APIRouter(prefix='/auth' , tags=["customers"])

SessionDep = Annotated[Session , Depends(get_session)]

def commit_or_rollback(session:SessionDep , status:int , errorMsg:str):
    try:
        session.commit()
    except IndentationError:
        session.rollback()  
        raise HTTPException(status , errorMsg)
          

@router.post("/signup" , response_model= AuthSignupResponse , status_code= status.HTTP_201_CREATED)
def customerSignup(data:CreateCustomerRequest, session:SessionDep):
    password_hash = PasswordHash.recommended()
    hashed_password = password_hash.hash(data.password)
    auth = Auth(
        user_name=data.user_name,
        password=hashed_password,
        customer_id= ''
    )
    session.add(auth)
    commit_or_rollback(session , status.HTTP_503_SERVICE_UNAVAILABLE , "Service not found")

@router.post("/login" , response_model=AuthLoginResponse)
def customerLogin(data:CustomerLoginRequest , session: SessionDep):
    pass  
    

