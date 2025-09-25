import os
from datetime import datetime
from fastapi import UploadFile, HTTPException
from repository.users.models.user import User
from typing import Optional
from core.config import get_config
from services.files import storage_service

config = get_config()
class ProfilePhotoService:
    def __init__(self):
        self.container_name = "user-profile-photos"
        
    async def upload_photo(self, file: UploadFile, user: User) -> str:
        """
        Uploads a profile photo to Azure Blob Storage.
        
        Args:
            file: UploadFile object containing the image
            user: User object for whom the photo is being uploaded
            
        Returns:
            str: The blob path of the uploaded photo (e.g., "user-profile-photos/user123/20230815123045.jpg")
            
        Raises:
            HTTPException: If file is not an image or upload fails
        """
        if not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=400, 
                detail="Only image files are allowed (JPEG, PNG, etc.)"
            )

        # Generate unique blob path with timestamp to prevent collisions
        file_ext = os.path.splitext(file.filename)[1].lower()
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        blob_path = f"{self.container_name}/{user.id}/{timestamp}{file_ext}"

        try:
            # Read file content and upload
            file_contents = await file.read()
            uploaded_path = storage_service.upload_file(file_contents, blob_path)
            return uploaded_path 
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to upload profile photo: {str(e)}"
            )
    def _make_full_url(self, blob_path: str) -> str:
        """Constructs URL using config values"""
        return (
            f"https://{config.azure_storage_connection_string}.blob.core.windows.net/{blob_path}"
        )
    async def get_photo_url(self, user: User) -> Optional[str]:
        """
        Returns full URL only if photo exists.
        
        Args:
            user: Should have user.photo_path (blob path) stored
            
        Returns:
            Optional[str]: Full public URL if exists, None otherwise
        """
        if not user.photo_path:  # Assuming you've renamed the field
            return None
            
        try:
            if AzureBlobService.blob_exists(user.photo_path):
                return self._make_full_url(user.photo_path)
            return None
        except Exception:
            return None

    async def delete_photo(self, blob_path: str) -> bool:
        """Accepts blob path (not URL) for deletion"""
        if not blob_path:
            return True
            
        try:
            AzureBlobService.delete_file(blob_path)
            return True
        except Exception:
            return False