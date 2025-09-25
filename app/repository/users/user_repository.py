from threading import Lock
from datetime import datetime

from repository import get_collection
from repository.roles import RoleRepository
from repository.roles.models.role import Permission
from repository.users.models.user import User
from typing import List, AsyncIterator


collection_name = "users"

roles_repository = RoleRepository()

class UserRepository:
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
        if not hasattr(self, "collection"):  # Prevent reinitialization
            self.collection = get_collection(collection_name)

    async def get_permissions(self, user_id:str) -> list[Permission]:
        """
        Get the permissions of a user.
        Args:
            user_id: The id of the user to get the permissions for.

        Returns: a list of permissions

        """
        user = self.get_by_id(user_id)
        if user:
            roles = await roles_repository.get_by_names(user.roles)
            permissions = set()
            for role in roles:
                permissions.update(role.permissions)
            return list(permissions)

    async def update_user(self, id_user: str, obj: dict):
        """
        Update a user document in the database.
        Args:
            id_user: The id of the user to update.
            obj: The object to update the user with.

        Returns: Updated user instance if successful, None otherwise
        """
        # Add/update the timestamp
        obj["updated_at"] = datetime.utcnow()
        result = self.collection.update_one({"_id": id_user}, {"$set": obj})
        if result.matched_count > 0:
            return self.get_by_id(id_user)
        return None


    def find_by_email(self, email:str) -> User|None:
        """
        Find a user by its email.
        Args:
            email: The email to search for in the database.

        Returns: a user model instance

        """
        document = self.collection.find_one({"email": email})
        if document:
            return User.from_dict(document)

    def insert_user(self, user:User):
        """
        Insert a user document into the database.
        Args:
            user: User model instance to be inserted.

        Returns: the inserted document id for the user document

        """
        user.password = user.get_password_hash()
        return self.collection.insert_one(user.to_dict()).inserted_id

    def get_by_id(self, id:str) -> User|None:
        """
        Find a user by its id.
        Args:
            id: The id to search for in the database.

        Returns: a user model instance

        """
        document = self.collection.find_one({"_id": id})
        if document:
            return User.from_dict(document)

    def update_password(self, user:User, password:str):
        """
        Update a user password.
        Args:
            user: The user to update the password for.
            password: The new password.

        Returns: the updated document id for the user document

        """
        user.password = password
        user.password = user.get_password_hash()
        result = self.collection.update_one({"_id": user.get_id()}, {"$set": {"password": user.password}})
        return result.matched_count > 0
    
    async def update_profile_photo(self, user_id: str, photo_path: str):
        """
        Update a user's profile photo URL.
        
        Args:
            user_id: The id of the user to update.
            photo_path: The new photo URL.

        Returns: 
            Optional[User]: Updated user instance if successful, None otherwise
        """
        return await self.update_user(
            user_id,
            {"photo_path": photo_path}
        )

    async def delete_profile_photo(self, user_id: str):
        """
        Remove a user's profile photo URL.
        
        Args:
            user_id: The id of the user to update.

        Returns: 
            Optional[User]: Updated user instance if successful, None otherwise
        """
        return await self.update_user(
            user_id,
            {"photo_path": None}
        )
    @staticmethod 
    def get_all_users() -> List[User]:
        """Get all users without streaming"""
        collection = get_collection("users")
        users = []
        for user_dict in collection.find({}):  # <-- NOT async for
            users.append(User.from_dict(user_dict))
        return users