import mimetypes
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import HTTPException
from google import genai
from io import BytesIO
from google.genai.types import UploadFileConfig

from repository.files_vault.files_collection_repository import FileCollectionRepository
from repository.files_vault.models.file import FileCollection, GeminiFileData
from services.files import storage_service

file_collection_repository = FileCollectionRepository()

class GeminiFileService:
    def __init__(self, api_key=None, client=None):
        if client is not None:
            self.client = client
        elif api_key is not None:
            self.client = genai.Client(api_key=api_key)
        else:
            raise ValueError("Either api_key or client must be provided")

    def list_files(self):
        return self.client.files.list()

    def upload_file_to_gemini(self,file: FileCollection):
        file_like = BytesIO(storage_service.download_file(file.file_path))
        file_like.name = file.name
        file_like.seek(0)
        mime_type, _ = mimetypes.guess_type(file.name)
        if not mime_type:
            mime_type = "application/octet-stream"
        uploaded_file = self.client.files.upload(
            file=file_like,
            config=UploadFileConfig(mime_type=mime_type)
        )
        return uploaded_file


    def get_gemini_file(self, file_id: ObjectId)-> GeminiFileData:
        file: FileCollection = file_collection_repository.get_by_id(str(file_id))
        if file is None:
            raise HTTPException(status_code=404,detail="File not found")
        gemini_file = file.metadata.get("gemini_file")
        if gemini_file and datetime.fromisoformat(gemini_file["expirationTime"] ) > datetime.now(timezone.utc):
          return GeminiFileData(
              mimeType=gemini_file["mimeType"],
              fileUri=gemini_file["fileUri"],
              expirationTime=gemini_file["expirationTime"]
          )
        else:
          uploaded_file = self.upload_file_to_gemini(file)
          if not uploaded_file:
              raise ValueError("Failed to upload file to Gemini")

          gemini_file_data = GeminiFileData(
              mimeType=uploaded_file.mime_type,
              fileUri=uploaded_file.uri,
              expirationTime=uploaded_file.expiration_time
          )

          file.metadata['gemini_file'] = gemini_file_data
          file_collection_repository.update(str(file.id), {"metadata.gemini_file": gemini_file_data.to_dict()})
          return gemini_file_data


