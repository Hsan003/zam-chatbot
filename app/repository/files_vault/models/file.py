from datetime import datetime
from enum import Enum
from typing import List, Optional

from bson import ObjectId
from pydantic import Field

from repository import BaseModel, MongoBaseModel


class FileType(str, Enum):
    ANALYSIS = "analysis"
    DOCUMENT = "document"
    TEMPLATE = "template"

class GeminiFileData(BaseModel):
    mimeType: str
    fileUri: str
    expirationTime: datetime
    def to_dict(self):
        return {
            "mimeType": self.mimeType,
            "fileUri": self.fileUri,
            "expirationTime": self.expirationTime.isoformat() if self.expirationTime else None
        }

class FileCollection(BaseModel):
    name: str = Field(...)
    userid: str = Field(...)
    file_path: Optional[str] = None
    last_modified: Optional[str] = None
    
    # MongoDB _id field, aliased as id in model
    id: Optional[ObjectId] = Field(default=None, alias="_id")

    model_config = {
        "arbitrary_types_allowed": True,
        "populate_by_name": True,
    }

    def to_dict(self) -> dict:
        """Convert to dictionary for MongoDB storage."""
        return {
            "name": self.name,
            "userid": self.userid,
            "_id": self.id,
            "file_path": self.file_path,
            "last_modified": self.last_modified,
        }

    @classmethod
    def from_dict(cls, data: dict):
        """Create instance from dictionary, converting id to ObjectId."""
        _id = data.get("_id") or data.get("id")
        if _id and not isinstance(_id, ObjectId):
            _id = ObjectId(_id)
        return cls(
            name=data.get("name"),
            userid=data.get("userid"),
            id=_id,
            file_path=data.get("file_path"),
            last_modified=data.get("last_modified"),
        )