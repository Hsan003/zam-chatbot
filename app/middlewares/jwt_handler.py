from fastapi import security, Security, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt, JWTError
from starlette import status

from core.config import get_config
from core.security import get_current_user

config = get_config()
class JWT_TOKEN:
    @staticmethod
    def validate_user(credentials: HTTPAuthorizationCredentials = Security(security.HTTPBearer())):
        user = get_current_user(credentials)
        # Then check roles
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return user

    @staticmethod
    async def validate_user_ws(token: str, websocket):
        try:
            payload = jwt.decode(
                token,
                config.public_key,
                algorithms=[config.algo],
                options={"verify_aud": False}
            )
            username: str = payload.get("sub")

            if username is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Unauthorized"
                )
            return payload
        except JWTError:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)

