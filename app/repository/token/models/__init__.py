import secrets
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional

from bson import ObjectId, DatetimeMS
from pydantic import Field

from repository import BaseModel, MongoBaseModel


def generate_token():
    """
    Generate a new token.
    Returns: a new token

    """
    return secrets.token_hex(64)

class Purpose(Enum):
    RESET_PASSWORD = "reset_password"

expiration_minutes = 60

class Token(MongoBaseModel):
    token: str = Field(...)
    purpose: Purpose = Field(...)
    is_used: bool = Field(...)
    expires_at: datetime = Field(...)
    user_id: str = Field(...)

    def __init__(self,  purpose: Purpose, is_used: bool, user_id: str,
                 _id: Optional[ObjectId] = None,token: str = None):
        if _id is None:
            _id = ObjectId()  
        if token is None:
            token = generate_token()
        
        super().__init__(_id=_id, token=token, purpose=purpose, is_used=is_used, user_id=user_id, expires_at=datetime.now() + timedelta(minutes=expiration_minutes))
        self.purpose = purpose
        self.is_used = is_used
        self.token = token
        self.expires_at = datetime.now() + timedelta(minutes=expiration_minutes)
        self.user_id = user_id
        self._id = _id

    @classmethod
    def from_dict(cls, token_dict: dict):
        return cls(
            token=token_dict.get('token'),
            purpose=token_dict.get('purpose'),
            is_used=token_dict.get('is_used'),
            user_id=token_dict.get('user_id'),
            _id=token_dict.get('_id')
        )

    @property
    def id(self):
        return str(self._id)

    def is_expired(self) -> bool:
        return datetime.now() > self.expires_at