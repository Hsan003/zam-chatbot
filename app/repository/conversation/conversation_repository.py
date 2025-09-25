# repositories/conversation.py
from threading import Lock
from typing import Optional

from bson import ObjectId

from repository import get_collection
from repository.conversation.models.conversation import Conversation

collection_name = "conversations"

class ConversationRepository:
    _instance = None
    _lock = Lock()

    def __new__(cls):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
                    cls._instance.collection = get_collection(collection_name)
                    cls._instance.collection.create_index([("user_id", 1)])
        return cls._instance


    def __init__(self):
        if not hasattr(self, "collection"):
            self.collection = get_collection(collection_name)

    def create(self, conversation: Conversation) -> Conversation:

        inserted = self.collection.insert_one(conversation.to_dict())
        conversation._id = inserted.inserted_id
        return conversation

    def get(self, conversation_id: str) -> Optional[Conversation]:
        document = self.collection.find_one({"_id": conversation_id})
        if document:
            return Conversation.from_dict(document)

    def get_by_user_id(self, user_id: str) -> list[Conversation]:
        documents = self.collection.find({"user_id": user_id})
        return [Conversation.from_dict(document) for document in documents]

    def update(self, conversation_id: str, obj: dict) -> str:
        return self.collection.update_one({"_id": conversation_id}, {"$set": obj})

    def get_by_id(self, conversation_id: str) -> Conversation:
        document = self.collection.find_one({"_id": conversation_id})
        if document:
            return Conversation.from_dict(document)

    def delete(self, conversation_id: str) -> None:
        self.collection.delete_one({"_id": conversation_id})
