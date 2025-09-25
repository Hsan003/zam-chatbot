from fastapi import APIRouter, Depends, Security
from core.security import get_current_user
from middlewares.jwt_handler import JWT_TOKEN
from schemas.users import UserUpdateRequest
from repository.users.models.user import User
from services.users import UserService

router = APIRouter(dependencies=[Security(JWT_TOKEN.validate_user)])

@router.get("/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Get information about the currently authenticated user

    Returns:
        dict: User information
    """
    return {
        "id": current_user.id,
        "email": current_user.email,
        "roles": current_user.roles,
        "first_name": current_user.firstname,
        "last_name": current_user.lastname,
    }

@router.put("/me")
async def update_current_user(
    update_data: UserUpdateRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Update the current user's information

    Args:
        update_data (UserUpdateRequest): Updated user information

    Returns:
        dict: Updated user information
    """
    update_dict = update_data.model_dump(exclude_unset=True)
    return await UserService.update_user(current_user, update_dict)