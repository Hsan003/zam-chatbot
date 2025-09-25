from pydantic import BaseModel, EmailStr

class UserUpdateRequest(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    profession: str | None = None
    address: str | None = None
