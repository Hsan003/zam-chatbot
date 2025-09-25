from abc import ABC, abstractmethod

class StorageInterface(ABC):
    @abstractmethod
    def upload_file(self, file, path: str): pass

    @abstractmethod
    def download_file(self, path: str)-> bytes: pass

    @abstractmethod
    def list_files(self, prefix: str = ""): pass

    @abstractmethod
    def delete_file(self, path: str): pass

    @abstractmethod
    def get_blob_size(self, path: str) -> int: pass
