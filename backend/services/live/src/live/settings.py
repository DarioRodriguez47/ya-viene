from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    redis_url: str
    network_url: str
    faults_enabled: bool = False
    port: int = Field(default=8000, ge=1, le=65535)
