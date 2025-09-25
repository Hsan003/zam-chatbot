from enum import Enum
from typing import TypedDict, Optional, Any, List
from datetime import datetime

from repository.messages.models.message import Message


class AgentResponse(TypedDict):
    response: Message
    conversation_id: str
    user_credits: float
    conversation_title: str

