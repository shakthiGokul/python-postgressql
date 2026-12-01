from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI , HTTPException, status
from redis import  RedisError

from server.api.v1.router import api_router as api_v1_router
from server.core.config import settings
from server.db.engine import engine
from server.db.redis_client import redis_client, redis_pool , RedisDep

API_V1_PREFIX = "/api/v1"

@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_client.ping()
    yield
    redis_pool.disconnect()
    engine.dispose()


app = FastAPI(
    title="CRM",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url=f"{API_V1_PREFIX}/openapi.json" if settings.DEBUG else None,
)

app.include_router(api_v1_router, prefix=API_V1_PREFIX)


# Kept outside the versioned prefix so load balancers / uptime checks have a stable URL
@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}

@app.get("/ready", tags=["health"])
def ready(redis: RedisDep):
    try:
        redis.ping()
    except RedisError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "redis unavailable") from None
    return {"status": "ready"}


def main():
    # Auto-reload is a dev convenience only
    uvicorn.run("server.main:app", reload=settings.DEBUG)


if __name__ == "__main__":
    main()
