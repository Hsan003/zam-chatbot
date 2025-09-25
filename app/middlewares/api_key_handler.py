from fastapi import WebSocket, HTTPException, status
from fastapi.security import APIKeyHeader
from fastapi.params import Security
from core.config import get_config

config = get_config()
api_key_header_auth = APIKeyHeader(name=config.api_key_name, auto_error=False)


class API_KEY:
    _api_key_header = APIKeyHeader(name=config.api_key_name, auto_error=False)

    @classmethod
    async def check_token_http(cls, api_key: str = Security(_api_key_header)):
        """For HTTP endpoints"""
        if api_key != config.api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API KEY"
            )
        return api_key

    @classmethod
    async def check_token_ws(cls, websocket: WebSocket):
        """For WebSocket endpoints"""
        api_key = websocket.query_params.get(config.api_key_name) or \
                  websocket.headers.get(config.api_key_name)

        if api_key != config.api_key:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid API Key"
            )
        return api_key