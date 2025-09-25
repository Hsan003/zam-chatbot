from repository import get_collection
from threading import Lock

from repository.messages.models.message import Message

collection_name = "messages"


class MessagesRepository:
    _instance = None
    _lock = Lock()

    def __new__(cls):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
                    cls._instance.collection = get_collection(collection_name)
                    cls._instance.collection.create_index([("conversation_id", 1)])
        return cls._instance

    def __init__(self):
        if not hasattr(self, "collection"):
            self.collection = get_collection(collection_name)

    def create(self, message:Message):
        """
        Create a new message in the database.
        Args:
            message: The message to create.

        Returns: the id of the created message

        """
        return self.collection.insert_one(message.to_dict()).inserted_id

    def get_by_id(self, message_id: str):
        """
        Get a message by its id.
        Args:
            message_id: The id of the message to get.

        Returns: a message model instance

        """
        document = self.collection.find_one({"_id": message_id})
        if document:
            return Message.from_dict(document)

    def get_by_conversation_id(self, conversation_id: str):
        """
        Get all messages of a conversation.
        Args:
            conversation_id: The id of the conversation to get the messages for.

        Returns: a list of message model instances

        """
        documents = self.collection.find({"conversation_id": conversation_id})
        return [Message.from_dict(document) for document in documents]

    def delete_by_conversation_id(self, conversation_id: str):
        """
        Delete all messages of a conversation.
        Args:
            conversation_id: The id of the conversation to delete the messages for.

        Returns: the number of deleted messages

        """
        return self.collection.delete_many({"conversation_id": conversation_id})

    def insert_many(self,messages:list[Message]):
        """
        Insert many messages in the database.
        Args:
            messages: The messages to insert.

        Returns: the ids of the inserted messages

        """
        return self.collection.insert_many([message.to_dict() for message in messages]).inserted_ids
        