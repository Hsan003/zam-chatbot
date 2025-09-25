from typing import List

from bson import ObjectId
from fastapi import HTTPException
from openai import OpenAI

from core.config import get_config
from repository.conversation.models.conversation import Conversation
from repository.messages.models.message import Message, RoleMessage
from repository.users.models.user import User
from repository.conversation.conversation_repository import ConversationRepository
from repository.messages.messages_repository import MessagesRepository
from services.files import file_collection_repository, FilesVaultService

conversation_repository = ConversationRepository()
messages_repository = MessagesRepository()

max_token = 8192

config = get_config()

class ConversationManager:


    @staticmethod
    def get_conversations(user:User):
        return conversation_repository.get_by_user_id(str(user.id))


    @staticmethod
    def get_conversation_history(conversation_id:str)-> List[Message]:
        """
        Retrieves the conversation history for a given conversation ID.
        """
        return messages_repository.get_by_conversation_id(conversation_id)


    def get_messages_with_files(conversation_id: str):
        pipeline = [
            {"$match": {"conversation_id": conversation_id}},
            {"$sort": {"created_at": 1}},
            {
                "$lookup": {
                    "from": "files",  # change if your collection is named differently
                    "localField": "files",
                    "foreignField": "_id",
                    "as": "files_info"
                }
            }
        ]
        results = messages_repository.collection.aggregate(pipeline)
        messages = []
        for doc in results:
            doc["files"] = doc.pop("files_info", [])
            doc["_id"] = str(doc["_id"])
            messages.append(doc)

        return messages

    @staticmethod
    def add_message(message: Message, user:User)-> Message:
        """
        Adds a message to a conversation. If the conversation does not exist, it creates a new one.
        """
        # Validate conversation exists
        conversation = conversation_repository.get_by_id(message.conversation_id)
        if not conversation:
            conversation = conversation_repository.create(
                Conversation(user_id=str(user.id), title="Conversation", _id=ObjectId())
            )
            conversation_id = str(conversation.id)
        else:
            if conversation.user_id != str(user.id):
                raise HTTPException(status_code=403, detail="You are not allowed to access this conversation.")
        #TODO: add token count validation
        """
        if count_tokens(message_content) > max_token:
            raise HTTPException(status_code=400, detail="Message exceeds the maximum token limit.")
        """

        message_id = messages_repository.create(message)
        message._id = message_id

        if message.files:
            conversation.files.extend([str(file_id) for file_id in message.files if str(file_id) not in conversation.files])
            conversation_repository.update(message.conversation_id, {"files": conversation.files})

        return message



    @staticmethod
    def delete_conversation(conversation_id:str):
        conversation = conversation_repository.get_by_id(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found.")
        conversation_repository.delete(conversation_id)
        messages_repository.delete_by_conversation_id(conversation_id)
        return {"message": "Conversation deleted successfully."}

    @staticmethod
    def delete_messages_by_conversation_id(conversation_id: str):
        messages = messages_repository.get_by_conversation_id(conversation_id)

        file_ids = []
        for msg in messages:
            file_ids.extend(msg.files)
            if audio := msg.audio:
                file_ids.append(audio)

        # Filter only files with folder = None
        valid_ids = file_collection_repository.filter_files_with_no_folder(file_ids)
        FilesVaultService.delete_files_by_ids(valid_ids)

        return messages_repository.delete_by_conversation_id(conversation_id)

