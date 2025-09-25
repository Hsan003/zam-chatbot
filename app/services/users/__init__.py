from fastapi import HTTPException
from starlette import status
from datetime import datetime
from bson import ObjectId

from repository.users.models.user import User
from repository.users.user_repository import UserRepository
from services.profile_photo import ProfilePhotoService

user_repository = UserRepository()
profile_photo=ProfilePhotoService()

class UserService:
    @staticmethod
    def validate_update_data(update_dict: dict):
        """Validate update data dictionary"""
        if not update_dict:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No update data provided"
            )

        for key, value in update_dict.items():
            if isinstance(value, str) and not value.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Field '{key}' cannot be empty"
                )

    @staticmethod
    def validate_user_data(user_data: dict):
        """Validate user data dictionary"""
        for key, value in user_data.items():
            if isinstance(value, str) and not value.strip():
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Invalid user data: '{key}' is empty"
                )
    @staticmethod
    async def get_user_profile(user: User) -> dict:
        """
        Get complete user profile data
        
        Args:
            user: User model instance
            
        Returns:
            dict: {
                "id": str,
                "email": str,
                "roles": List[str],
                "firstname": str,
                "lastname": str,
                "profession": str,
                "address": Optional[str],
                "photo_url": Optional[str],
                "created_at": str (ISO format),
                "updated_at": str (ISO format)
            }
        """
        try:
            photo_url = await profile_photo.get_photo_url(user)
            
            return {
                "id": str(user.id),
                "email": user.email,
                "roles": user.roles,
                "firstname": user.firstname,
                "lastname": user.lastname,
                "profession": user.profession,
                "address": user.address,
                "photo_url": photo_url,
                "created_at": user.created_at.isoformat(),
                "updated_at": user.updated_at.isoformat()
            }
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get user details",
            ) from e
        
    @staticmethod
    async def update_user(current_user_id: str, update_dict: dict) -> dict:
        """Update user and return user data"""
        UserService.validate_update_data(update_dict)
        
       # 2. Add automatic fields
        update_dict = {
            **update_dict,
            "updated_at": datetime.utcnow()
        }

        # 3. Perform update
        try:
            updated_user = await user_repository.update_user(
                current_user_id, 
                update_dict
            )
            if not updated_user:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="User update failed in database"
                )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error: {str(e)}"
            )

        # 4. Prepare response data
        try:
            user_instance = user_repository.get_by_id(current_user_id)
            photo_path = await profile_photo.get_photo_url(user=user_instance) 
            user_data = {
                "id": str(updated_user._id),  # Convert to string
                "email": updated_user.email,
                "roles": updated_user.roles,
                "firstname": updated_user.firstname,
                "lastname": updated_user.lastname,
                "profession": updated_user.profession,
                "address": updated_user.address,
                "photo_path": photo_path,
                "created_at": updated_user.created_at.isoformat(),
                "updated_at": updated_user.updated_at.isoformat()
            }
            
            UserService.validate_user_data(user_data)
            return user_data
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Data formatting error: {str(e)}"
            )