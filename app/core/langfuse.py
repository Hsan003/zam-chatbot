from langfuse import Langfuse
from core.config import get_config

config = get_config()

langfuse_client = Langfuse(
    secret_key=config.langfuse_secret_key,
    public_key=config.langfuse_public_key,
    host=config.langfuse_host
)
