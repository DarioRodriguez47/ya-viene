from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    network_url: str
    ingestion_url: str
    device_key: SecretStr
    seed: int = 1
    buses_per_direction: int = Field(default=8, ge=1, le=100)
    report_seconds: float = Field(default=2.0, gt=0)
    noise_meters: float = Field(default=8.0, ge=0)
    loss_rate: float = Field(default=0.02, ge=0, le=1)
    late_rate: float = Field(default=0.02, ge=0, le=1)
    duplicate_rate: float = Field(default=0.02, ge=0, le=1)
