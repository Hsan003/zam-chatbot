from typing import Optional

from bson import ObjectId

from repository.conversation.models.conversation import Conversation
from repository.messages.models.message import Message, RoleMessage
from repository.users.models.user import User
from repository.conversation.conversation_repository import ConversationRepository
from schemas.conversations import ConversationContext
from services.conversations.types import AgentResponse
from utils.agents import BaseAgent
from utils.agents.gemini_agent import GeminiAgent

from utils.conversation_manager import ConversationManager


class ConversationService:
    conversation_repository = ConversationRepository()


    @staticmethod
    def _initialize_conversation(
            conversation_id: Optional[str],
            user: User,
            conversation_title: str
    ) -> Conversation:
        if not conversation_id:
            conversation_id = ObjectId()
            conversation = Conversation(
                user_id=str(user.id),
                title=conversation_title,
                _id=conversation_id,
            )
            return ConversationService.conversation_repository.create(conversation)
        return ConversationService.conversation_repository.get_by_id(conversation_id)

    @staticmethod
    def _setup_agent(system_prompt: str, conversation_context: ConversationContext, min_tokens: Optional[int] = None) -> BaseAgent:
        #agent = DeepSeekAgent(system_prompt=system_prompt, min_tokens=min_tokens)
        agent = GeminiAgent(system_prompt=system_prompt,conversation_context=conversation_context, min_tokens=min_tokens)
        return agent

    @staticmethod
    def get_conversations(user: User):
        return ConversationService.conversation_repository.get_by_user_id(str(user.id))

    @staticmethod
    def get_conversation_by_id(conversation_id: str) -> Optional[Conversation]:
        return ConversationService.conversation_repository.get_by_id(conversation_id)

    def get_conversations_by_user(user: User):
        """
        Get all conversations for a user, optionally filtered by conversation type.
        """

        query = {"user_id": str(user.id)}
        
        return ConversationService.conversation_repository.find(
            query,
            sort=[("last_message_at", -1), ("last_update_at", -1)]
        )

    @staticmethod
    def delete_conversation(conversation_id: str):
        """
        Delete a conversation by ID.
        """
        conversation = ConversationService.get_conversation_by_id(conversation_id)
        if not conversation:
            raise ValueError("Conversation not found")

        ConversationManager.delete_messages_by_conversation_id(conversation_id)

        ConversationService.conversation_repository.delete(conversation_id)
        return True

    @staticmethod
    def delete_all_conversations(user: User):
        """
        Delete all conversations for a user, optionally filtered by conversation type.
        """
        query = {"user_id": str(user.id)}

        conversations = ConversationService.conversation_repository.find(query)
        for conversation in conversations:
            ConversationManager.delete_conversation(conversation.id)

    @staticmethod
    def update_title(conversation_id: str, new_title: str):
        """
        Update the title of a conversation.
        """
        if not new_title:
            raise ValueError("New title cannot be empty")

        updated_conversation = ConversationService.conversation_repository.update(
            conversation_id,
            {"title": new_title}
        )
        return updated_conversation