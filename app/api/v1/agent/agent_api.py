from fastapi import APIRouter, Depends, HTTPException

from core.security import get_current_user
from repository.users.models.user import User
from services.agent import GeneralAiService
from models.agent import AgentQuery
from utils.agent_tools import AgentTools

from pydantic import BaseModel

class QuickAIRequest(BaseModel):
    query: str
    tools: list[str] = []

router = APIRouter()

@router.post("/ai/quick")
def quick_ai(request: QuickAIRequest, user: User = Depends(get_current_user)):
    service = GeneralAiService()

    tools = []
    for tool_name in request.tools:
        if tool_name in AgentTools.TOOL_MAP:
            tools.append((AgentTools.TOOL_MAP)[tool_name](user))
        else:
            raise HTTPException(status_code=400, detail=f"Unknown tool: {tool_name}")

    print(f"🔥 Tools prepared for agent: {tools}")

    answer = service.run_agent(query=request.query, user=user, tools=tools)
    return {"answer": answer}
