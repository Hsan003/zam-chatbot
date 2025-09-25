import re
from dataclasses import dataclass, field

from fastapi import HTTPException
from typing import Optional, Dict, Any, Callable

from bson import ObjectId
from langfuse import observe
from core.langfuse import langfuse_client
from core.prompts import SystemPrompts, PromptType
from repository.conversation.models.conversation import Conversation
from repository.messages.models.message import Message, RoleMessage
from repository.users.models.user import User
from schemas.conversations import ConversationContext
from services.conversations import ConversationService, AgentResponse
from services.files import FilesVaultService
# from services.subscriptions.credit_service import CreditService   # 🔒 disabled credits
from utils.agent_tools import ToolFunctionSchema, AgentTools
from utils.conversation_manager import ConversationManager
from typing import List

from abc import abstractmethod
from utils.singleton import SingletonMeta

# credits_service = CreditService()   # 🔒 disabled credits


@dataclass
class ServiceOptions:
    """Configuration options for AI services."""
    load_history: bool = True
    save_first_user_message: bool = True
    save_audio_message: bool = True
    load_conversation_files: bool = True
    # use_credits: bool = True                         # 🔒 disabled credits
    # validate_user_credits: bool = True               # 🔒 disabled credits
    # allow_negative_credits: bool = True              # 🔒 disabled credits
    add_common_tools: bool = True

    # Additional options that subclasses might need
    custom_options: Dict[str, Any] = field(default_factory=dict)

    def get_custom_option(self, key: str, default: Any = None) -> Any:
        """Get a custom option value."""
        return self.custom_options.get(key, default)

    def set_custom_option(self, key: str, value: Any) -> None:
        """Set a custom option value."""
        self.custom_options[key] = value


class GeneralAiService(ConversationService, metaclass=SingletonMeta):

    def __init__(
        self,
        system_prompt_type: PromptType = PromptType.GENERAL,
        system_prompt_subtype: str = "basic_general_prompt",
        default_conversation_title: str = "General AI Conversation",
        options: Optional[ServiceOptions] = None,
    ):
        self.default_conversation_title = default_conversation_title

        self.system_prompt = {
            "type": system_prompt_type,
            "subtype": system_prompt_subtype,
        }
        self.options = options if options else ServiceOptions()

    def add_tools(self, agent, tools: Optional[List[ToolFunctionSchema]] = None):
        """Add tools specific to the subclass."""
        if tools:
            for tool in tools:
                agent.add_tool(
                    name=tool["name"],
                    description=tool["description"],
                    parameters=tool["parameters"],
                    function=tool["function"],
                )

    def get_prompt(self):
        """Get the system prompt for the conversation."""
        return SystemPrompts.get_prompt(
            prompt_type=self.system_prompt["type"],
            subtype=self.system_prompt["subtype"],
        )

    # 🔒 disabled credits
    # def check_credits(self, user: User) -> float | None:
    #     """Check if the user has sufficient credits to start a conversation."""
    #     if self.options.validate_user_credits and self.options.use_credits:
    #         user_credits = credits_service.get_credit_balance(user.id)
    #         if user_credits <= 0:
    #             raise HTTPException(
    #                 status_code=403,
    #                 detail="Insufficient credits to start a conversation."
    #             )
    #         return user_credits
    #     return None

    # 🔒 disabled credits
    # def use_credits(
    #     self,
    #     user: User,
    #     credits: float,
    #     user_credits: float = None,
    #     conversation: Conversation | None = None,
    # ) -> float:
    #     """Deduct credits from the user for the conversation."""
    #     if self.options.use_credits:
    #         if user_credits is None:
    #             user_credits = credits_service.get_credit_balance(user.id)
    #         if user_credits <= credits and not self.options.allow_negative_credits:
    #             raise HTTPException(
    #                 status_code=403,
    #                 detail="Insufficient subscriptions to continue the conversation."
    #             )
    #     if conversation:
    #         return credits_service.use_credits(
    #             user.id,
    #             credits,
    #             conversation.conversation_type,
    #             conversation.title,
    #             {"conversation_id": conversation.id},
    #         )
    #     else:
    #         return credits_service.use_credits(
    #             user.id,
    #             credits,
    #             self.default_conversation_type,
    #             self.default_conversation_title,
    #             {"conversation_id": None},
    #         )

    def create_conversation(
        self,
        user: User,
        conversation_title: Optional[str] = None,
    ) -> Conversation:
        conversation_title = conversation_title or self.default_conversation_title

        return ConversationService._initialize_conversation(
            conversation_id=None,
            user=user,
            conversation_title=conversation_title,
        )

    def add_common_tools(self, agent, user: User):
        self.add_tools(agent, [AgentTools.get_generate_pdf_from_html_tool()])

    def handle_conversation(
        self,
        query: str,
        user: User,
        refined_query: str = None,
        files: List[ObjectId] = None,
        audio: ObjectId = None,
        conversation_id: Optional[str] = None,
        conversation: Optional[Conversation] = None,
        conversation_title: Optional[str] = None,
        system_prompt: Optional[str] = None,
        tools: Optional[List[ToolFunctionSchema]] = None,
        save_user_messages: bool = True,
        process_agent_message: "Callable[[Message], Message]" = lambda message: message,
    ) -> AgentResponse:
        # conversation_type removed (since credits disabled)
        conversation_title = conversation_title or self.default_conversation_title

        # user_credits = self.check_credits(user)   # 🔒 disabled credits

        is_new_conversation = conversation_id is None and conversation is None

        if not conversation:
            conversation = ConversationService._initialize_conversation(
                conversation_id=conversation_id,
                user=user,
                conversation_title=conversation_title,
            )

        if not system_prompt:
            system_prompt = self.get_prompt()

        conversation_context = ConversationContext(
            conversation=conversation,
            user=user,
        )

        agent = ConversationService._setup_agent(system_prompt, conversation_context)

        message = Message(
            content=query,
            refined_content=refined_query,
            role=RoleMessage(RoleMessage.USER.value),
            conversation_id=conversation.id,
            files=files,
            audio=audio,
        )

        if self.options.load_conversation_files and conversation.files:
            agent.load_conversation_files(conversation.files)

        conversation_history = []
        if self.options.load_history and not is_new_conversation:
            conversation_history = ConversationManager.get_conversation_history(
                conversation.id
            )

        conversation_history.append(message)
        agent.load_conversation_history(conversation_history)

        if self.options.add_common_tools:
            self.add_common_tools(agent, user)
        self.add_tools(agent, tools)

        agent_response, token_usage = agent.run()

        agent_message = self._to_agent_message(agent_response, conversation.id)
        agent_message = process_agent_message(agent_message)

        if save_user_messages and not (
            is_new_conversation and not self.options.save_first_user_message
        ):
            self.save_message(message, user)

        agent_message = ConversationManager.add_message(
            message=agent_message,
            user=user,
        )

        # user_credits = self.use_credits(user, agent.token_to_credits(token_usage), user_credits, conversation)  # 🔒 disabled credits

        if is_new_conversation or conversation.title == self.default_conversation_title:
            generate_title_response = self.generate_conversation_title(
                conversation.id, user
            )
            # user_credits = generate_title_response.get("user_credits", user_credits)  # 🔒 disabled credits
            conversation.title = generate_title_response.get(
                "title", conversation.title
            )

        return {
            "response": self.fill_message_files(agent_message),
            "conversation_id": conversation.id,
            **({"token_usage": token_usage} if token_usage is not None else {}),
            # "user_credits": user_credits,   # 🔒 disabled credits
            "conversation_title": conversation.title,
        }
    
    @observe()
    def run_agent(
        self,
        query: str,
        user: User,
        files: List[ObjectId] = None,
        audio: ObjectId = None,
        system_prompt: Optional[str] = None,
        tools: Optional[List[ToolFunctionSchema]] = None,
    ) -> str:
        """Use the AI agent to process a query without starting a new conversation."""

        

        # Preparation (setup agent and message)
        conversation_context = ConversationContext(
            conversation=None,
            user=user,
        )
        

        agent = ConversationService._setup_agent(
            system_prompt, conversation_context=conversation_context
        )
        self.add_tools(agent, tools)
        message = Message(
            content=query,
            role=RoleMessage(RoleMessage.USER.value),
            files=files,
            audio=audio,
            conversation_id="",
        )
        agent.load_conversation_history([message])

        # LLM call (no need for manual span here if you don’t need internal spans)
        agent_response, total_token_usage = agent.run()

        # Optionally deduct credits after LLM success
        # self.use_credits(user, agent.token_to_credits(total_token_usage), user_credits)

        return agent_response

    def save_message(self, message: Message, user: User):
        if message.audio and not self.options.save_audio_message:
            message.audio = None

        if not message or message.is_empty():
            return None

        ConversationManager.add_message(
            message=message,
            user=user,
        )
        return None

    def _to_agent_message(self, agent_response: str, conversation_id: str) -> Message:
        file_ids = re.findall(r"\[FILE:([^]]+)]", agent_response)
        cleaned_content = re.sub(r"\[FILE:[^]]+]", "", agent_response).strip()

        return Message(
            content=cleaned_content,
            files=file_ids,
            role=RoleMessage.ASSISTANT.value,
            conversation_id=conversation_id,
        )

    def generate_conversation_title(self, conversation_id: str, user: User):
        conversation = ConversationService.get_conversation_by_id(conversation_id)
        conversation_context = ConversationContext(
            conversation=conversation,
            user=user,
        )
        system_prompt = (
            "You are an AI assistant that generates a concise and descriptive title for a conversation based on its content. "
            "Respond ONLY with the title, no other text, and do not answer or continue the conversation itself. "
            "The title should reflect the main topic or theme, be no longer than 4 words, and not include any special characters or punctuation."
        )

        agent = ConversationService._setup_agent(system_prompt, conversation_context)
        agent.load_conversation_history(
            ConversationManager.get_conversation_history(conversation_id)
        )
        agent_response, tokens = agent.run()
        title = agent_response.strip()
        if not title:
            raise HTTPException(
                status_code=400, detail="Failed to generate a conversation title."
            )

        ConversationService.update_title(conversation.id, title)

        # used_credits = agent.token_to_credits(tokens)   # 🔒 disabled credits
        # user_credits = self.use_credits(user, used_credits, conversation=conversation)  # 🔒 disabled credits

        return {
            "title": title,
            # "used_credits": used_credits,      # 🔒 disabled credits
            # "user_credits": user_credits       # 🔒 disabled credits
        }

    def fill_message_files(self, message: Message):
        """Fill the message files with actual file data."""
        if not message.files:
            return message

        files = []
        for file_id in message.files:
            file = FilesVaultService.get_file(file_id)
            if file:
                files.append(file)

        message.files = files
        return message
