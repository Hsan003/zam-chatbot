from enum import Enum

import pymongo
from bson import ObjectId
from typing import Optional
from pinecone import ServerlessSpec, Pinecone

from core.config import get_config

config = get_config()

pinecone_api_key = config.pinecone_api_key

pc = Pinecone(api_key=pinecone_api_key)

class ClientDB:
    client = None

    @staticmethod
    def create_client():
        """Create a MongoDB client."""
        if ClientDB.client is None:
            ClientDB.client = pymongo.MongoClient(config.cosmos_connection_string)
        return ClientDB.client

class BaseModel ():
    """Base model class that provides methods for serialization and deserialization."""
    def __init__(self, _id: Optional[ObjectId] = None, **kwargs):
        self._id = _id or str(ObjectId())
        self.__dict__.update(kwargs)

    def to_dict(self):
        """Convert the model instance to a dictionary."""
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, Enum):  # Check if the value is an Enum
                result[key] = value.value
            elif isinstance(value, ObjectId):
                result[key] = str(value)
            else:
                result[key] = value
        return result

    @property
    def id(self):
        return self._id


def insert_sample_document(collection, document):
    """Insert a sample document and return the contents of its _id field."""
    document_id = collection.insert_one(document.to_dict()).inserted_id
    return document_id


def get_collection(collection_name):
    """Get the collection if it exists, else raise an error."""
    client = ClientDB.create_client()
    db = client[config.cosmos_db_name]

    # Check if the database exists
    if config.cosmos_db_name not in client.list_database_names():
        raise ValueError(f"Database {config.cosmos_db_name} does not exist.")

    # Check if the collection exists
    collection = db.get_collection(collection_name)
    if collection is None or collection_name not in db.list_collection_names():
        # Create the collection if it does not exist
        collection = db.create_collection(collection_name)

    return collection

def get_index(index_name, dimension=None):
    if index_name not in pc.list_indexes().names():
        pc.create_index(index_name,
                        dimension=config.embedding_dim if dimension is None else dimension,
                        metric="cosine",
                        spec=ServerlessSpec(
                                cloud="aws",
                                region="us-east-1"
                                )
                        )
    return pc.Index(index_name)


from typing import Optional
from bson import ObjectId
from enum import Enum

from pydantic import Field, BaseModel


class MongoBaseModel(BaseModel):
    """Base model class that provides methods for serialization and deserialization."""

    def __init__(self, _id: Optional[ObjectId] = None, **kwargs):
        # Ensure the Pydantic BaseModel's __init__ is called
        super().__init__(**kwargs)  # Pydantic handles setting attributes
        self._id = _id or str(ObjectId())  # Set _id if it's not provided

    def to_dict(self) -> dict:
        """Convert the model instance to a dictionary."""
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, Enum):  # Check if the value is an Enum
                result[key] = value.value
            elif isinstance(value, ObjectId):
                result[key] = str(value)  # Convert ObjectId to string
            else:
                result[key] = value
        return result

    class Config:
        """
        Pydantic configuration for serializing MongoDB data.
        """
        # Define custom serialization for MongoDB's ObjectId to string
        json_encoders = {
            ObjectId: str  # Convert ObjectId to string when serializing to JSON
        }

    @property
    def id(self) -> str:
        """Return the string representation of the _id."""
        return str(self._id)

    def __eq__(self, other) -> bool:
        """Compare two models for equality based on _id."""
        if isinstance(other, MongoBaseModel):
            return self._id == other._id
        return False

    def __repr__(self) -> str:
        """Represent the model as a string."""
        return f"<{self.__class__.__name__} _id={self._id}>"
