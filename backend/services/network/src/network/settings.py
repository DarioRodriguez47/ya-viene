from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    network_data_file: Path = Path("data/network.json")
    port: int = Field(default=8000, ge=1, le=65535)
