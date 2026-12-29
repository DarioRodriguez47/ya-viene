from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    redis_url: str
    network_url: str
    port: int = Field(default=8000, ge=1, le=65535)
