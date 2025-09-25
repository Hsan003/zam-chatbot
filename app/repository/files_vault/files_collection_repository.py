from repository import get_collection
from threading import Lock
from typing import List
from repository.files_vault.models.file import FileCollection


collection_name = "files"

class FileCollectionRepository:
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

    def create(self, file: FileCollection):
        """
        Create a new file in the database.
        Args:
            file: The file to create.

        Returns: the id of the created file

        """
        return self.collection.insert_one(file.to_dict()).inserted_id

    def get_by_id(self, file_id: str):
        """
        Get a file by its id.
        Args:
            file_id: The id of the file to get.

        Returns: a file model instance

        """
        document = self.collection.find_one({"_id": file_id})
        if document:
            return FileCollection.from_dict(document)


    def get_by_user_id(self, user_id: str):
        """
        Get all files of a user.
        Args:
            user_id: The id of the user to get the files for.

        Returns: a list of file model instances

        """
        documents = self.collection.find({"userid": user_id})
        files_to_return = [FileCollection.from_dict(document) for document in documents]
        return files_to_return

    def delete_by_user_id_and_name(self, user_id: str, name: str):
        """
        Delete a file by its user id and name.
        Args:
            user_id: The id of the user to delete the file for.
            name: The name of the file to delete.

        Returns: the deleted document id for the file document

        """
        return self.collection.delete_one({"user_id": user_id, "name": name})

    def get_by_user_id_and_name(self, user_id: str, name: str):
        """
        Get a file by its user id and name.
        Args:
            user_id: The id of the user to get the file for.
            name: The name of the file to get.

        Returns: a file model instance

        """
        document = self.collection.find_one({"user_id": user_id, "name": name})
        if document:
            return FileCollection.from_dict(document)

    def update(self, file_id: str, obj: dict):
        """
        Update a file document in the database.
        Args:
            file_id: The id of the file to update.
            obj: The object to update the file with.

        Returns: the updated document id for the file document

        """
        return self.collection.update_one({"_id": file_id}, {"$set": obj})

    def get_by_ids(self, file_ids: List[str]) -> List[FileCollection]:
        """
        Get multiple files by their IDs.
        
        Args:
            file_ids: A list of file ID strings.

        Returns:
            A list of FileCollection objects corresponding to the found documents.
            Only returns documents that were found (may be less than input if some IDs don't exist).
            
        Raises:
            ValueError: If any of the provided IDs are not valid ObjectId strings.
        """

        # If _id fields are strings in DB:
        cursor = self.collection.find({"_id": {"$in": file_ids}})
        # If _id fields are ObjectIds in DB (you must convert):
        # cursor = self.collection.find({"_id": {"$in": [ObjectId(fid) for fid in file_ids]}})
        return [FileCollection.from_dict(doc) for doc in cursor]