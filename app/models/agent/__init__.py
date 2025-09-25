from typing import Optional
from openai import BaseModel


class AgentQuery(BaseModel):
    query: str
    tools: Optional[list[str]] = None
    context: Optional[str] = None