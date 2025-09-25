from typing import Optional

from bson import ObjectId
from pydantic import BaseModel, EmailStr
from sympy.logic.algorithms.z3_wrapper import clause_to_assertion

from repository.users.models.user import User


class RequestLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse:
    """
    Model for a user response.
    Attributes:
        id: The id of the user.
        email: The email of the user.
    """
    def __init__(self,user: User):
        self.id = str(user.id)
        self.email = user.email

class UserCreateRequest(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    profession: Optional[str] = None
    address: Optional[str] = None
    photo: Optional[str] = None

    def to_user(self):
        return User(
            _id=ObjectId(),
            email=self.email,
            password=self.password,
            first_name=self.first_name,
            last_name=self.last_name,
            is_verified=False,
            roles=["user"], #TODO: check this
            profession=self.profession,
            address=self.address,
            photo=self.photo
        )

class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ForgetPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    password: str
    token: str

class VerifyEmailRequest(BaseModel):
    email: EmailStr
    token: str