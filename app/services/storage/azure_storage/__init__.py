from typing import Dict
from azure.storage.blob import BlobServiceClient
from azure.core.exceptions import ResourceNotFoundError, ServiceRequestError
import logging

logger = logging.getLogger(__name__)
from core.config import get_config
from services.storage import StorageInterface
from utils.singleton import SingletonMeta

class AzureBlobService(StorageInterface):
    def __init__(self):
        config = get_config()
        self._blob_client = BlobServiceClient.from_connection_string(
            config.azure_storage_connection_string
        ).get_container_client(config.azure_container_name)

    def upload_file(self,file, path: str):
        """
        Uploads a file to a specific folder path in Azure Blob Storage.
        :param file: File object to upload.
        :param path: Target path in the container (e.g., "folder1/subfolder/file.txt").
        """
        try:
            blob_client = self._blob_client.get_blob_client(path)
            blob_client.upload_blob(file, overwrite=True)
            return path
        except Exception as e:
            raise RuntimeError(f"Failed to upload file: {e}")

    def download_file(self,path: str)-> bytes:
        """
        Downloads a file from a specific folder path in Azure Blob Storage.
        :param path: Path of the file in the container.
        :return: The content of the file as bytes.
        """
        try:
            blob_client = self._blob_client.get_blob_client(path)
            download_stream = blob_client.download_blob()
            return download_stream.readall()
        except Exception as e:
            raise RuntimeError(f"Failed to download file: {e}")

    def list_files(self,prefix: str = ""):
        """
        Lists files in a specific folder path.
        :param prefix: Folder path to list (e.g., "folder1/subfolder/").
        :return: List of file paths.
        """
        try:
            return [blob.name for blob in self._blob_client.list_blobs(name_starts_with=prefix)]
        except Exception as e:
            raise RuntimeError(f"Failed to list files: {e}")

    def delete_file(self, path: str):
        """
        Deletes a file from a specific folder path in Azure Blob Storage.
        :param path: Path of the file in the container.
        """
        try:
            blob_client = self._blob_client.get_blob_client(path)
            blob_client.delete_blob()
        except Exception as e:
            raise RuntimeError(f"Failed to delete file: {e}")


    def get_blob_size(self, path: str) -> int:
        """
        Retrieves the size (in bytes) of a blob in Azure Blob Storage.
        :param path: Path of the blob in the container.
        :return: Size of the blob in bytes.
        """
        try:
            blob_client = self._blob_client.get_blob_client(path)
            return blob_client.get_blob_properties().size
        except Exception as e:
            raise RuntimeError(f"Failed to get size for blob '{path}': {e}")

    def blob_exists(self, blob_path: str) -> bool:
        """
        Check if a blob exists in Azure Blob Storage.

        Args:
            blob_path: Full path to the blob (e.g., "container/folder/file.txt")

        Returns:
            bool: True if blob exists, False otherwise
        """
        try:
            print("Checking blob existence for:", blob_path)
            #from main import blob_service_client
            blob_client = self._blob_client.get_blob_client(blob_path)
            blob_client.get_blob_properties()  # Lightweight HEAD request
            return True
        except ResourceNotFoundError:
            logger.info("Blob not found", extra={"blob_path": blob_path})
            return False
        except ServiceRequestError as e:
            logger.warning(f"Temporary failure checking blob: {blob_path}")
            return None

        except Exception as e:
            logger.error(
                "Failed to check blob existence",
                exc_info=True,
                extra={
                    "blob_path": blob_path,
                    "error_type": type(e).__name__,
                    "error_details": str(e)
                }
            )
            raise RuntimeError(f"Error checking blob existence: {e}")

    def get_extracted_files(self, user_id: str) -> list[Dict[str, str]]:
        """
        Retrieves the text content and filenames of all `.txt` files uploaded by a specific user.

        Args:
            user_id (str): The ID of the user (used to filter files under their folder).

        Returns:
            List[Dict[str, str]]: A list of dictionaries, each containing 'filename' and 'content'.
        """
        try:
            # Assuming .txt files are stored under zam/files/{user_id}/...
            prefix = f"zam/files/{user_id}/extracted/"
            all_blobs = self.list_files(prefix=prefix)

            # Filter only .txt files
            txt_blobs = [blob for blob in all_blobs if blob.endswith(".txt")]

            texts = []
            for blob_path in txt_blobs:
                try:
                    content = self.download_file(blob_path).decode("utf-8")
                    filename = blob_path.split("/")[-1]
                    texts.append({"filename": filename, "content": content})
                except Exception as e:
                    logger.warning(f"Failed to download or decode {blob_path}: {e}")
            return texts

        except Exception as e:
            raise RuntimeError(f"Failed to retrieve extracted text files for user {user_id}: {e}")
