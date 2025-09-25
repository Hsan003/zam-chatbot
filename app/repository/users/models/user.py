from calendar import firstweekday
from typing import Optional, List
from pydantic import Field, EmailStr
from bson import ObjectId
from repository import BaseModel, MongoBaseModel
from datetime import datetime


class User(MongoBaseModel):
    firstname: str = Field(...)
    lastname: str = Field(...)
    profession: Optional[str] = Field(...)
    email: str = Field(...)
    password: str = Field(...)
    roles: List[str] = Field(...)
    address: Optional[str] = Field(None)
    photo_path: Optional[str] = Field(None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_verified: bool = Field(default=False)

    def __init__(
        self,
        firstname: str,
        lastname: str,
        email: str,
        password: str,
        roles: List[str],
        profession : Optional[str] = None,
        address: Optional[str] = None,
        photo_path: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        is_verified: bool = False,
        _id: Optional[ObjectId] = None,
    ):
        created_at = created_at or datetime.utcnow()
        updated_at = updated_at or datetime.utcnow()
        super().__init__(
            firstname=firstname,
            lastname=lastname,
            profession=profession,
            email=email,
            password=password,
            roles=roles,
            address=address,
            photo_path=photo_path,
            created_at=created_at,
            updated_at=updated_at,
            is_verified=is_verified,
            _id=_id
        )

    @classmethod
    def from_dict(cls, user_dict: dict):
        # Handle legacy 'name' field by splitting into first/last names
        if 'name' in user_dict and not user_dict.get('firstname'):
            names = user_dict['name'].split(' ', 1)
            firstname = names[0] if names else ''
            lastname = names[1] if len(names) > 1 else ''
        else:
            firstname = user_dict.get('firstname', '')
            lastname = user_dict.get('lastname', '')

        # Ensure neither field is empty
        firstname = firstname
        lastname = lastname

        return cls(
            firstname=firstname,
            lastname=lastname,
            profession=user_dict.get('profession', ''),
            email=user_dict.get('email'),
            password=user_dict.get('password'),
            roles=user_dict.get('roles', []),
            address=user_dict.get('address'),
            photo_path=user_dict.get('photo_path'),
            created_at=user_dict.get('created_at'),
            updated_at=user_dict.get('updated_at'),
            is_verified=user_dict.get('is_verified', False),
            _id=user_dict.get('_id')
        )

    def get_full_name(self):
        return f"{self.firstname} {self.lastname}"

    def get_password_hash(self):
        from core.security import get_password_hash
        return get_password_hash(self.password)

    def verify_password(self, plain_password: str):
        from core.security import verify_password
        return verify_password(plain_password, self.password)

    def get_id(self):
        return self._id

    @property
    def id(self):
        return self._id

    def update(self, **kwargs):
        """Update user fields and set updated_at timestamp"""
        for key, value in kwargs.items():
            if hasattr(self, key) and value is not None:
                setattr(self, key, value)
        self.updated_at = datetime.utcnow()

    @property
    def is_admin(self) -> bool:
        return 'admin' in self.roles