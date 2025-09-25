from enum import Enum


class CategoriesFiles(Enum):
    """
    Enum to represent the categories of files that can be stored in the Azure Blob Storage.
    """
    IMAGES = 'images'
    VIDEOS = 'videos'
    DOCUMENTS = 'documents'
    OTHERS = 'others'
    UNKNOWN = 'unknown'