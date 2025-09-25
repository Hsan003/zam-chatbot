import os

from services.storage import StorageInterface


class LocalStorageService(StorageInterface):
    def __init__(self, base_path="local_storage"):
        self.base_path = base_path
        os.makedirs(self.base_path, exist_ok=True)

    def _full_path(self, path: str):
        return os.path.join(self.base_path, path)

    def upload_file(self, file, path: str):
        try:
            full_path = self._full_path(path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "wb") as f:
                if hasattr(file, "read"):
                    f.write(file.read())
                else:
                    f.write(file)  # if it's already bytes
            return path
        except Exception as e:
            raise RuntimeError(f"Failed to upload file: {e}")

    def download_file(self, path: str)-> bytes:
        try:
            full_path = self._full_path(path)
            with open(full_path, "rb") as f:
                return f.read()
        except Exception as e:
            raise RuntimeError(f"Failed to download file: {e}")

    def list_files(self, prefix: str = ""):
        try:
            dir_path = self._full_path(prefix)
            return [os.path.relpath(os.path.join(dp, f), self.base_path)
                    for dp, _, filenames in os.walk(dir_path)
                    for f in filenames]
        except Exception as e:
            raise RuntimeError(f"Failed to list files: {e}")

    def delete_file(self, path: str):
        try:
            os.remove(self._full_path(path))
        except Exception as e:
            raise RuntimeError(f"Failed to delete file: {e}")

    def get_blob_size(self, path: str) -> int:
        try:
            return os.path.getsize(self._full_path(path))
        except Exception as e:
            raise RuntimeError(f"Failed to get size: {e}")
