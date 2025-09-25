from threading import Lock
from typing import Type, TypeVar, Generic

from repository import get_collection

T = TypeVar('T')

class BaseRepository(Generic[T]):
    _instances = {}
    _lock = Lock()

    def __new__(cls, collection_name: str, model: Type[T]):
        if (cls, collection_name) not in cls._instances:
            with cls._lock:
                if (cls, collection_name) not in cls._instances:
                    instance = super().__new__(cls)
                    instance.collection = get_collection(collection_name)
                    instance.model = model
                    cls._instances[(cls, collection_name)] = instance
        return cls._instances[(cls, collection_name)]

    def insert(self, item: T):
        return self.collection.insert_one(item.to_dict()).inserted_id

    def get_by_id(self, item_id: str) -> T | None:
        document = self.collection.find_one({"_id": item_id})
        return self.model.from_dict(document) if document else None

    def update(self, item_id: str, data: dict):
        return self.collection.update_one({"_id": item_id}, {"$set": data})

    def delete_by_id(self, item_id: str):
        return self.collection.delete_one({"_id": item_id})

    def find_by_fields(self, **kwargs) -> list[T]:
        documents = self.collection.find(kwargs)
        return [self.model.from_dict(doc) for doc in documents]

    def delete_by_fields(self, **kwargs):
        return self.collection.delete_many(kwargs)

    def get_collection(self):
        return self.collection
