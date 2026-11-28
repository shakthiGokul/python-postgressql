from typing import Annotated

from fastapi import APIRouter , Depends , HTTPException , status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from server.db.session import get_session
from server.schemas.auth_schema import AuthResponse , CreateCustomerRequest
router = APIRouter(prefix='/auth' , tags=["customers"])

SessionDep = Annotated[Session , Depends(get_session)]

@router.post("/signup" , response_model= AuthResponse , status_code= status.HTTP_201_CREATED)
def customerSignup(data:CreateCustomerRequest, session:SessionDep):
    pass

