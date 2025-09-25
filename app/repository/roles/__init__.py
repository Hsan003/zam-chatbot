from repository import get_collection
from repository.roles.models.role import Role

collection_name = "roles"


class RoleRepository:

    _instance = None

    def __new__(cls):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, "collection"):  # Prevent reinitialization
            self.collection = get_collection(collection_name)

    def find_by_name(self, name: str) -> Role | None:
        """
        Find a role by its name.
        Args:
            name: The name to search for in the database.

        Returns: a role model instance

        """
        document = self.collection.find_one({"name": name})
        if document:
            return Role.from_dict(document)

    def insert_role(self, role: Role):
        """
        Insert a role document into the database.
        Args:
            role: Role model instance to be inserted.

        Returns: the inserted document id for the role document

        """
        return self.collection.insert_one(role.to_dict()).inserted_id

    def get_by_id(self, id_role: str) -> Role | None:
        """
        Find a role by its id.
        Args:
            id_role: The id to search for in the database.

        Returns: a role model instance

        """
        document = self.collection.find_one({"_id": id_role})
        if document:
            return Role.from_dict(document)

    async def get_by_names(self, names: list[str]) -> list[Role]:
        """
        Find roles by their names.
        Args:
            names: The names to search for in the database.

        Returns: a list of role model instances

        """
        documents = self.collection.find({"name": {"$in": names}})
        result = []
        for doc in documents:
            role = Role.from_dict(doc)
            result.append(role)
        return result