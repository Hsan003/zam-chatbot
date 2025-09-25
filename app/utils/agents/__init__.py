from abc import ABC, abstractmethod
from typing import List, Literal, Optional, Dict, Callable, Any, Tuple

from bson import ObjectId

from core.config import get_config
from repository.messages.models.message import Message
from schemas.conversations import ConversationContext
from utils.agent_tools import ToolFunctionSchema
from utils.agent_tools.types import ToolParameters


class BaseAgent(ABC):
    def __init__(self, system_prompt: str, conversation_context: ConversationContext ,min_tokens: Optional[int] = None):
        self.conversation_context = conversation_context
        self.system_prompt = system_prompt
        self.min_tokens = min_tokens
        self.discussion_history: List[dict] = []
        self.conversation_files : List[ObjectId] = []
        self.tools: Dict[str, ToolFunctionSchema] = {}
        self.config = get_config()

    @abstractmethod
    def run(self, user_input: Message|None=None, max_iterations: int = 15) -> Tuple[str,int]:
        """
            Run the agent with the provided user input and return the response and token count.
        """
        pass

    @abstractmethod
    def add_message_to_message_history(self,message: Message):
        pass

    @abstractmethod
    def load_conversation_history(self, messages: List[Message]):
        pass

    def load_conversation_files(self, files: List[str]):
        self.conversation_files.extend(files)

    def add_tool(self, name: str, description: str, parameters: dict, function: Callable):
        self.tools[name] = ToolFunctionSchema(
            name=name,
            description=description,
            parameters=ToolParameters(**parameters),
            function=function
        )
    def token_to_credits(self, token_count: int) -> float:
        """
        Convert token count to subscriptions.
        """
        return token_count / float(self.config.token_to_credit_ratio)


