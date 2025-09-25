from typing import Dict, List

from services.rag.qa_generator import QAGenerator
from utils.agents.gemini_agent import GeminiAgent
from services.files import FilesVaultService
from repository.qa import QARepository

qa_repo = QARepository()
def extract_questions_from_files(user_id: str) -> List[Dict[str, str]]:
    gemini_agent = GeminiAgent(
        system_prompt = (
        "You are a helpful assistant. Always return plain text. "
        "Do NOT use Markdown formatting (like **, *, lists, or headings). "
        "Only output clean, unformatted question and answer text."
        )
    )
    qa_generator_service = QAGenerator(gemini_agent, None)
    context = FilesVaultService.get_extracted_texts_by_user(user_id=user_id)
    qa_pairs = qa_generator_service.generate_questions(context)
    qa_repo.insert_many(user_id=user_id, qa_list=qa_pairs)
    return qa_pairs

