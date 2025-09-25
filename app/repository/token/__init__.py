import secrets
from threading import Lock

from repository import get_collection
from repository.token.models import Token

collection_name = "tokens"

class TokenRepository:
    _instance = None
    _lock = Lock()

    def __new__(cls, *args, **kwargs):
        """Control instance creation to ensure only one instance exists."""
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, "collection"):
            self.collection = get_collection(collection_name)

    def create(self, token: Token):
        """
        Create a new token in the database.
        Args:
            token: The token to create.

        Returns: the id of the created token

        """
        return self.collection.insert_one(token.to_dict())

    def get_by_token(self, token: str):
        """
        Get a token by its token.
        Args:
            token: The token to get.

        Returns: a token model instance

        """
        document = self.collection.find_one({"token": token})
        if document:
            return Token.from_dict(document)

    def get_by_user_id(self, user_id: str):
        """
        Get all tokens of a user.
        Args:
            user_id: The id of the user to get the tokens for.

        Returns: a list of token model instances

        """
        documents = self.collection.find({"user_id": user_id})
        return [Token.from_dict(document) for document in documents]

    def delete_by_token(self, token: str):
        """
        Delete a token by its token.
        Args:
            token: The token to delete.

        Returns: the deleted token

        """
        return self.collection.delete_one({"token": token})

    def update(self, id_token: str, obj: dict):
        """
        Update a token document in the database.
        Args:
            id_token: The id of the token to update.
            obj: The object to update the token with.

        Returns: the updated document id for the token document

        """
        return self.collection.update_one({"_id": id_token}, {"$set": obj})
