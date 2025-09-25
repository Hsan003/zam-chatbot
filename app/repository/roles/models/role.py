from enum import Enum
from typing import List, Optional

from bson import ObjectId
from pydantic import  Field

from repository import MongoBaseModel


class Permission(str, Enum):
    ADMIN = "admin"
    USER = "user"


class Role(MongoBaseModel):
    name: str = Field(...)
    permissions: List[Permission] = Field(...)

    def __init__(self, name: str, permissions: List[Permission], _id: Optional[ObjectId] = None):
        super().__init__(_id=_id, name=name, permissions=permissions)
        self.name = name
        self.permissions = permissions
        self._id = _id

    @classmethod
    def from_dict(cls, role_dict: dict):
        return cls(
            name=role_dict.get('name'),
            permissions=role_dict.get('permissions'),
            _id=role_dict.get('_id')
        )