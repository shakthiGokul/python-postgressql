import redis
from typing import Annotated
from fastapi import Depends

from server.core.config import settings

redis_base_url = settings.REDIS_URL.get_secret_value()
redis_pool = redis.BlockingConnectionPool.from_url(redis_base_url,max_connections= settings.REDIS_MAX_CONNECTIONS, timeout = settings.REDIS_TIMEOUT_SECONDS , socket_connect_timeout=settings.REDIS_TIMEOUT_SECONDS, socket_timeout=settings.REDIS_TIMEOUT_SECONDS , health_check_interval=30,decode_responses = True  )

redis_client = redis.Redis(connection_pool=redis_pool)

def get_redis()->redis.Redis:
    return redis_client

RedisDep = Annotated[redis.Redis, Depends(get_redis)]
