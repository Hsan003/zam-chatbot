# api/services/role_initializer.py
from typing import List, Dict

from bson import ObjectId

from repository.roles import RoleRepository
from repository.roles.models.role import Permission, Role


class RoleInitializerService:
    def __init__(self, role_repository: RoleRepository):
        self.role_repository = role_repository
        self.predefined_roles: List[Dict] = [
            {
                "name": "admin",
                "permissions": [Permission.ADMIN],
            },
            {
                "name": "user",
                "permissions": [Permission.USER],
            }
        ]

    async def initialize_roles(self):
        """Populate database with predefined roles if they don't exist"""
        for role_data in self.predefined_roles:
            existing_role = self.role_repository.find_by_name(role_data["name"])
            if not existing_role:
                new_role = Role(
                    _id=ObjectId(),
                    name=role_data["name"],
                    permissions=role_data["permissions"]
                )
                self.role_repository.insert_role(new_role)
                print(f"Created role: {role_data['name']}")


async def initialize_roles():
    role_repository = RoleRepository()
    initializer = RoleInitializerService(role_repository)
    await initializer.initialize_roles()