# -----------------------
# YAML Bot Config
# -----------------------

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List
from pydantic import BaseModel
import yaml


class Tool(BaseModel):
    name: str
    enabled: bool

class RetrieverArgs(BaseModel):
    index_path: str
    embed_model: str
    chunk_size: int
    overlap: int
    top_k: int

class ReaderArgs(BaseModel):
    model_name: str
    prompt_template: str
    temperature: float

class Reader(BaseModel):
    type: str
    args: ReaderArgs

class RagConfig(BaseModel):
    enabled: bool
    backend: str
    retriever_args: RetrieverArgs
    reader: Reader

class MemoryConfig(BaseModel):
    enabled: bool
    window_size: int

class MockTool(BaseModel):
    input: Dict[str, Any]
    response: Dict[str, Any]

class MockRag(BaseModel):
    query: str
    context: str

class Scenario(BaseModel):
    user: str
    expected_bot: str

class TestEnv(BaseModel):
    enabled: bool
    mock_tools: Dict[str, MockTool]
    mock_rag: MockRag
    scenarios: List[Scenario]

class BotSettings(BaseModel):
    chatbot_id: str
    system_prompt: str
    temperature: float
    category: str
    tools: List[Tool]
    rag: RagConfig
    memory: MemoryConfig
    test_env: TestEnv


@lru_cache()
def load_bot_settings(path: str = "core/support_bot.yaml") -> BotSettings:
    with open(Path(path), "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return BotSettings(**data)
