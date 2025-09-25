from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from api.v1 import v1_routing
from core.config import get_config
from middlewares.response_wrapper import ResponseWrapperMiddleware
from repository import ClientDB
from azure.storage.blob import BlobServiceClient
from utils.redis import redis_client  

from starters.roles_init import initialize_roles

config = get_config()
origins = ["*"]


client_db = ClientDB.create_client()

blob_service_client = BlobServiceClient.from_connection_string(config.azure_storage_connection_string).get_container_client(config.azure_container_name)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Redis connection
    await redis_client.connect()
    # Initialize roles on startup
    await initialize_roles()

    # Add other startup events here
    yield
    # Cleanup Redis connection
    await redis_client.disconnect()

    # Add shutdown events here
app = FastAPI(title=config.app_name,lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.add_middleware(
    ResponseWrapperMiddleware
)

# health check
@app.get("/health")
async def health_check():
    return {"status": "ok"}
app.include_router(v1_routing.router)
