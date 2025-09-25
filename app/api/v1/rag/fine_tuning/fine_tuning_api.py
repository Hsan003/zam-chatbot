from fastapi import APIRouter, Depends, Form

from services.rag.fine_tuning.evaluation import evaluate_all_rag_models
from services.files import FilesVaultService
from services.rag.qa_generator.extract_questions import extract_questions_from_files
from core.security import get_current_user
from repository.users.models.user import User
from services.rag.qa_generator import QAGenerator


router = APIRouter()

@router.get("/generate-qa")
def generate_q_a_pairs(user: User = Depends(get_current_user)):
    """
    Generate question and answer pairs from a given context.
    """
    response = extract_questions_from_files(user.get_id())
    return response

@router.post("/retrieve-text")
def retrieve_text(query: str = Form(...), user: User = Depends(get_current_user)):
    """
    Retrieve text from pinecone based on the user's query.
    """
    response = FilesVaultService.retrieve_text(
        query_text=query,
        user=user,
        score_threshold=0.45,
    )
    return response

@router.get("/load-qa")
def load_qa_pairs(user: User = Depends(get_current_user)):
    """
    Load question and answer pairs from the repository.
    """
    response = QAGenerator.load_questions(user.get_id())
    return response

@router.get("/evaluate-models")
async def evaluate_models(user: User = Depends(get_current_user)):
    """
    Evaluate all RAG models for the user.
    """
    response = await evaluate_all_rag_models(user)
    return response