from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx

router = APIRouter()

class ExternalRequest(BaseModel):
    url: str
    method: str = "GET"  # GET, POST, etc.
    headers: dict = None
    params: dict = None
    json: dict = None

class ExternalResponse(BaseModel):
    status_code: int
    data: dict | str

@router.post("/call", response_model=ExternalResponse)
async def call_external_api(request: ExternalRequest):
    async with httpx.AsyncClient() as client:
        try:
            response = await client.request(
                method=request.method.upper(),
                url=request.url,
                headers=request.headers,
                params=request.params,
                json=request.json
            )
            try:
                data = response.json()
            except ValueError:
                data = response.text
            return ExternalResponse(status_code=response.status_code, data=data)
        except httpx.RequestError as e:
            raise HTTPException(status_code=500, detail=f"Request failed: {e}")