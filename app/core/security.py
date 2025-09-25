from datetime import datetime, timedelta
from typing import Any, Dict, List

from fastapi import Depends, Security, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from starlette import status

from core.config import get_config
from repository.roles.models.role import Permission
from repository.users.models.user import User
from repository.users.user_repository import UserRepository

config = get_config()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
user_repository = UserRepository()


def verify_password(plain_password: str, hashed_password: str):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str):
    return pwd_context.hash(password)

def create_token(
    data: Dict[str, Any],
    expires_delta: timedelta,
    key: str,
    algorithm: str
) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + expires_delta
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, key, algorithm=algorithm)

def create_access_token(data: dict) -> str:
    expires_delta = timedelta(minutes=config.access_token_expire_minutes)
    return create_token(
        data,
        expires_delta,
        config.private_key,
        config.algo
    )

def create_refresh_token(data: dict) -> str:
    expires_delta = timedelta(days=config.refresh_token_expire_days)
    return create_token(
        data,
        expires_delta,
        config.private_key,
        config.algo
    )

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            config.public_key,
            algorithms=[config.algo],
            options={"verify_aud": False}
        )
        return payload
    except JWTError:
        raise







def get_current_user(
        credentials: HTTPAuthorizationCredentials = Security(security)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token = credentials.credentials
        payload = jwt.decode(
            token,
            config.public_key,
            algorithms=[config.algo],
            options={"verify_aud": False}
        )
        user_id = payload.get("sub")
        if not user_id:
            raise credentials_exception

        user = user_repository.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        return user

    except JWTError:
        raise credentials_exception


def permission_guard(required_permissions: List[Permission]):
    async def dependency(current_user: User = Depends(get_current_user)):
        # Get permissions from database
        permissions = await user_repository.get_permissions(str(current_user.id))

        # Check for missing permissions
        missing = [perm for perm in required_permissions if perm not in permissions]

        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permissions: {', '.join([p.value for p in missing])}"
            )
        return current_user

    return Depends(dependency)