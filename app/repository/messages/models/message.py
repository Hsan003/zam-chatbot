# models/conversation.py
import enum
from datetime import datetime
from importlib.metadata import files

from pydantic import Field
from typing import List, Optional
from bson import ObjectId

from repository import BaseModel, MongoBaseModel


class RoleMessage(enum.Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

    def __str__(self):
        return self.value

class Message(MongoBaseModel):
    content: str
    refined_content: str|None = Field(None)
    role: RoleMessage
    created_at: datetime = Field(...)
    conversation_id: str = Field(...)
    files: Optional[List[str]] = Field(...)
    audio: Optional[str] = Field(...)
    metadata: Optional[dict] = Field(default_factory=dict)

    def __init__(self, content: str, role: RoleMessage, conversation_id: str,files: Optional[List[ObjectId]] = None, audio: Optional[ObjectId] = None, refined_content: Optional[str] = None,
                 _id: Optional[ObjectId] = None, created_at: datetime = datetime.now(), metadata: Optional[dict] = None):
        super().__init__(_id=_id, content=content, role=role, conversation_id=conversation_id, files=files, audio=audio, created_at=created_at, refined_content=refined_content, metadata=metadata)
        self.content = content
        self.refined_content = refined_content
        self.role = role
        self.conversation_id = conversation_id
        self.files = files or []
        self.audio = audio
        self.created_at = created_at
        self._id = _id
        self.metadata = metadata or {}

    @classmethod
    def from_dict(cls, message_dict: dict):
        return cls(
            content=message_dict.get('content'),
            refined_content=message_dict.get('refined_content'),
            role=message_dict.get('role'),
            conversation_id=message_dict.get('conversation_id'),
            files=message_dict.get('files', []),
            audio=message_dict.get('audio'),
            _id=message_dict.get('_id'),
            created_at=message_dict.get('created_at'),
            metadata=message_dict.get('metadata', {})
        )

    def to_dict(self):
        data = {
            "_id": str(self._id) if self._id else None,
            "content": self.content,
            "refined_content": self.refined_content,
            "role": str(self.role),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "conversation_id": self.conversation_id,
            "files": [str(file_id) for file_id in self.files] if self.files else [],
            "audio": str(self.audio) if self.audio else None,
            "metadata": self.metadata or {}
        }
        if data.get('_id') is None:
            data.pop('_id', None)
        return data

    @property
    def id(self):
        return str(self._id)

    def is_empty(self):
        return not self.content.strip() and not self.files and not self.audio