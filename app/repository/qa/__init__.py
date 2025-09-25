from datetime import datetime
from threading import Lock
from typing import List, Dict, Optional

from repository import get_collection


collection_name = "qa"


class QARepository:
    _instance = None
    _lock = Lock()

    def __new__(cls, *args, **kwargs):
        """Ensure only one instance exists (singleton pattern)."""
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, "collection"):
            self.collection = get_collection(collection_name)

    def insert_many(self, user_id: str, qa_list: List[Dict[str, str]]) -> Optional[str]:
        """
        Insert all QA pairs in a single document (not grouped by file).

        Args:
            user_id: ID of the user.
            qa_list: List of QA dicts.

        Returns:
            Inserted document ID.
        """
        if not qa_list:
            return None

        now = datetime.utcnow()
        document = {
            "user_id": user_id,
            "qas": qa_list,
            "created_at": now
        }

        result = self.collection.insert_one(document)
        return str(result.inserted_id)

    def find_by_user_id(self, user_id: str) -> List[Dict[str, str]]:
        """
        Return a list of all QA pairs from all documents belonging to a user.

        Returns:
            List of QA dicts.
        """
        cursor = self.collection.find({"user_id": user_id})
        qas = []
        for doc in cursor:
            qas.extend(doc.get("qas", []))  # merge all QAs from all docs
        return qas


    def delete_by_user_id(self, user_id: str) -> int:
        """
        Delete all QA pairs for a user.

        Args:
            user_id: The user's ID.

        Returns:
            Count of deleted documents.
        """
        result = self.collection.delete_many({"user_id": user_id})
        return result.deleted_count
