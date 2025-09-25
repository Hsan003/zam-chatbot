from functools import lru_cache
from pathlib import Path
from typing import List, Dict, Optional, Any
from dotenv import load_dotenv
import os
import yaml
from pydantic.v1 import BaseSettings
from pydantic import BaseModel


# Manually load .env from project root
load_dotenv(dotenv_path=Path(__file__).resolve().parents[2] / ".env")  # <== FIXED

# -----------------------
# Load RSA key
# -----------------------

def _get_key(filename: str) -> str:
    key_path = Path(__file__).parent.parent.parent / "keys" / filename
    if not key_path.exists():
        raise FileNotFoundError(f"{key_path} not found in keys directory")
    return key_path.read_text()


# -----------------------
# ENV-based Settings
# -----------------------

class Settings(BaseSettings):
    app_name: str = "suits_you_backend"
    access_token_expire_minutes: int = 1440  # 24 hours
    refresh_token_expire_days: int = 7
    algo: str = "RS256"
    cosmos_connection_string: str = ""
    cosmos_db_name: str = ""
    storage_type: str = ""
    azure_storage_connection_string: str = ""
    azure_container_name: str = ""
    private_key: str = ""
    public_key: str = ""
    pinecone_api_key: str  # Required
    pinecone_index_name: str  # Required
    embedding_model: str = "text-embedding-3-large"
    embedding_dim: int = 3072
    encryption_key: str = ""
    deepseek_api_key: str = ""
    frontend_url: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_api_version: str = "2024-02-15-preview"
    redis_url: str = ""
    gemini_api_key: str = ""
    gemini_model: str = ""
    serper_api_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_public_key: str = ""
    langfuse_host: str = ""

    class Config:
        env_file = ".env"

    def __init__(self):
        super().__init__()
        self.private_key = _get_key("private.pem")
        self.public_key = _get_key("public.pem")


@lru_cache()
def get_config():
    return Settings()
