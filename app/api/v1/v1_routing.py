from fastapi import APIRouter, Security

from api.v1.auth import auth_api
from api.v1.rag.files import files_api
from api.v1.users import users_api 
from api.v1.rag.fine_tuning import fine_tuning_api
from api.v1.agent import agent_api
from api.v1.external import external_api
from middlewares.jwt_handler import JWT_TOKEN

base_url = "/api/v1"
router = APIRouter(prefix=base_url, tags=["v1"])

# Public routes (no JWT required)
router.include_router(
    auth_api.router,
    prefix="/auth",
    tags=["auth", "v1"]
)

# Protected routes (JWT required)
protected_routes = [
    (files_api.router, "/files", "files"),
    (users_api.router, "/users", "users"),
    (files_api.router, "/rag/files", "files"),
    (fine_tuning_api.router, "/rag/fine-tuning", "fine-tuning"),
    (agent_api.router, "/agent", "agent"),
    (external_api.router, "/external", "external"),  # Added external API router
]

for route, prefix, tag in protected_routes:
    router.include_router(
        route,
        prefix=prefix,
        tags=[tag, "v1"],
        dependencies=[Security(JWT_TOKEN.validate_user)]
    )
