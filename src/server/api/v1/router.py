from fastapi import APIRouter

from server.api.v1.auth_api import router as auth_router
from server.api.v1.customers_api import router as customers_router

# Every v1 endpoint is registered here; main.py mounts this once under /api/v1.
# A future breaking change gets its own v2 package and router, mounted alongside.
api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(customers_router)
