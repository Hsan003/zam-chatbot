from datetime import datetime
from enum import Enum

from pydantic import Field
from typing import List, Optional
from bson import ObjectId

from repository import MongoBaseModel


class Conversation(MongoBaseModel):
    user_id: str
    title: str
    created_at:datetime = Field(None)
    last_update_at: datetime = Field(None)
    files: Optional[list[str]] = Field(None)  # List of file IDs or paths associated with the conversation

    def __init__(self, user_id: str, title: str, _id: Optional[ObjectId] = ObjectId(), created_at=datetime.now(),
                 last_update_at=datetime.now(),
                 files: Optional[list[ObjectId]] = None):
        super().__init__(_id=_id, user_id=user_id, title=title, created_at=created_at, last_update_at=last_update_at)
        self.user_id = user_id
        self.title = title
        self._id = _id
        self.last_update_at = last_update_at
        self.created_at = created_at
        self.files = files or []


    @classmethod
    def from_dict(cls, data):
        return cls(
            user_id=data.get('user_id'),
            title=data.get('title'),
            _id=data.get('_id'),
            created_at=data.get('created_at'),
            last_update_at=data.get('last_update_at'),
            files= data.get('files', [])
        )


