from fastapi import APIRouter

from schemas.auth import ResetPasswordRequest
from schemas.auth import RequestLogin, UserResponse, UserCreateRequest, RefreshTokenRequest, \
    ForgetPasswordRequest
from services.auth import AuthService
from fastapi import APIRouter

router = APIRouter()


@router.post("/login")
async def login(request: RequestLogin):
    return AuthService.login(request)


@router.post("/register")
async def register(user_data: UserCreateRequest):
    return AuthService.register(user_data)


@router.post("/refresh")
async def refresh_token(request: RefreshTokenRequest):
    return AuthService.refresh_token(request.refresh_token)

@router.post("/forget-password")
async def forget_password(request: ForgetPasswordRequest):
    return AuthService.forget_password(request)

@router.post("/reset-password")
async def reset_password(request: ResetPasswordRequest):
    return AuthService.reset_password(token=request.token,password=request.password)