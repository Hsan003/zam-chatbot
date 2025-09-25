from fastapi import HTTPException

from starlette import status

from core.security import create_access_token, create_refresh_token, decode_token
from schemas.auth import ForgetPasswordRequest
from schemas.auth.__init__ import RequestLogin, UserCreateRequest
from repository.token import TokenRepository
from repository.token.models import Purpose, Token
from repository.users.models.user import User
from repository.users.user_repository import UserRepository
from utils.emails import EmailConfig
from dotenv import load_dotenv
import os

load_dotenv()

FRONTEND_URL = os.getenv("FRONTEND_URL")

user_repository = UserRepository()
token_repository = TokenRepository()
class AuthService:

    @staticmethod
    def authenticate_user(email: str, password: str) -> User | None:
        user = user_repository.find_by_email(email)
        if not user or not user.verify_password(password):
            return None
        return user

    @staticmethod
    def login(request: RequestLogin):
        """
        Login to the application.
        Args:
            request: RequestLogin model instance containing the login credentials.

        Returns: a dictionary containing the login message and the API key

        """


        user = AuthService.authenticate_user(request.email, request.password)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
            )
        if not user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User is not verified. Please check your email for verification.",
            )
        access_token = create_access_token(data={"sub": str(user.id), "roles": [str(r) for r in user.roles], "email": user.email})
        refresh_token = create_refresh_token(data={"sub": str(user.get_id())})

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "id": str(user.get_id()),
        }


    @staticmethod
    def register(request: UserCreateRequest):
        existing_user = user_repository.find_by_email(request.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists"
            )
        return user_repository.insert_user(request.to_user())

    @staticmethod
    def refresh_token(refresh_token: str):
        payload = decode_token(refresh_token)
        id_user = payload.get("sub")
        print(id_user)
        if not id_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )
        user = user_repository.get_by_id(id_user)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        access_token = create_access_token(data={"sub": str(user.get_id()), "roles": user.roles, "email": user.email})
        return {"access_token": access_token}

    @staticmethod
    def forget_password(request:ForgetPasswordRequest):
        user = user_repository.find_by_email(request.email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_200_OK,
                detail="if the email is registered, a password reset link will be sent to the email"
            )
        token_obj = [t for t in  token_repository.get_by_user_id(user.id) if not t.is_expired() and t.purpose == Purpose.RESET_PASSWORD]
        if token_obj and len(token_obj) > 0:
            raise HTTPException(
                status_code=status.HTTP_200_OK,
                detail="if the email is registered, a password reset link will be sent to the email"
            )
        token_obj = Token(
            purpose=Purpose.RESET_PASSWORD,
            is_used=False,
            user_id=user.id
        )
        token_repository.create(token_obj)
        email_to_send = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Reset Password</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            background-color: #f4f4f4;
            text-align: center;
            padding: 20px;
        }}
        .container {{
            max-width: 500px;
            background-color: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0px 0px 10px rgba(0, 0, 0, 0.1);
            margin: auto;
            text-align: center
        }}
        .button {{
            display: inline-block;
            padding: 12px 20px;
            margin: 20px 0;
            font-size: 16px;
            background: linear-gradient(to right, black 0%, #3d4343 40%, #6dfe85 100%);
    transition: all 0.3s ease-in-out;
            text-decoration: none;
            border-radius: 5px;
            color: white !important;
            font-weight: bold;
        }}
        .button:hover {{
            background: linear-gradient(to right, #222222, #107c41, #5bc77a);
    
        }}
    </style>
</head>
<body>
    <div class="container">
        <h2>Reset Your Password</h2>
        <p>Click the button below to reset your password:</p>
        <a class="button" href="{FRONTEND_URL}/reset-password/{token_obj.token}">Reset Password</a>
        <p>If you didn’t request this, please ignore this email.</p>
    </div>
</body>
</html>
"""


        EmailConfig.send_email(
            destination=user.email,
            body=email_to_send,
            subject="Reset Password"
        )
        raise HTTPException(
            status_code=status.HTTP_200_OK,
            detail="if the email is registered, a password reset link will be sent to the email"
        )

    @staticmethod
    def reset_password(token: str, password: str):
        token_obj = token_repository.get_by_token(token)
        if not token_obj:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid token"
            )
        if token_obj.is_expired() or token_obj.is_used:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token expired or already used"
            )
        user = user_repository.get_by_id(token_obj.user_id)
        update_status=user_repository.update_password(user, password)
        token_repository.update(token_obj.id, {"is_used": True})
        raise HTTPException(
            status_code=status.HTTP_200_OK,
            detail="Password reset successfully"
        )