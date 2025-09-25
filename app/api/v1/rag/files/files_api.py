from typing import List
from fastapi import APIRouter, Depends, File, UploadFile
from repository.users.models.user import User
from core.security import get_current_user
from services.files import FilesVaultService

router = APIRouter()

@router.get("/list")
def list_files(user: User = Depends(get_current_user)):
    """
    List all files.
    """
    return FilesVaultService.list_files(user)

@router.post("/upload")
async def upload_files(files: List[UploadFile] = File(...), user: User = Depends(get_current_user)):
    for file in files:
        await FilesVaultService.upload_file(file, user)
    return {"message": f"{len(files)} file(s) uploaded successfully"}
