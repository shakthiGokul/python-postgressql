import os

from dotenv import load_dotenv

# APP_ENV picks the settings file: dev (default) -> .env.dev, staging -> .env.staging.
# Real environment variables (e.g. set by the hosting platform) always win,
# because load_dotenv does not override values that are already set.
APP_ENV = os.getenv("APP_ENV", "dev")
load_dotenv(f".env.{APP_ENV}")


class Settings:
    def __init__(self) -> None:
        self.APP_ENV = APP_ENV
        self.DEBUG = APP_ENV == "dev"
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise RuntimeError("DATABASE_URL is not set")
        self.DATABASE_URL = database_url
        self.POOL_SIZE = int(os.getenv("POOL_SIZE", 5))
        self.POOL_TIMEOUT = int(os.getenv("POOL_TIMEOUT", 30))
        self.MAX_OVERFLOW = int(os.getenv("MAX_OVERFLOW", 10))
        self.POOL_RECYCLE = int(os.getenv("POOL_RECYCLE", 300))
        jwt_secret_key = os.getenv("JWT_SECRET_KEY")
        if not jwt_secret_key:
            raise RuntimeError("JWT_SECRET_KEY is not set")
        self.JWT_SECRET_KEY = jwt_secret_key
        self.JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
        self.ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))


settings = Settings()
