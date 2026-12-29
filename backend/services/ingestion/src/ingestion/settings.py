from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    redis_url: str
    device_key: SecretStr = Field(min_length=1)
    # Five seconds of traffic at the 2,000 positions/s target: room for a tracking worker to be
    # replaced, well before predictions go stale or the streams start trimming (8 x 20,000).
    max_backlog: int = Field(default=10_000, ge=0)
    port: int = Field(default=8000, ge=1, le=65535)
