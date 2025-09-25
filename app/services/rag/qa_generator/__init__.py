import json
from typing import List, Dict

from repository.qa import QARepository

qa_repo = QARepository()
class QAGenerator:
    def __init__(self, gemini_agent, pinecone_service):
        self.gemini = gemini_agent
        self.pinecone = pinecone_service

    def generate_questions(self, context: str, num_questions: int = 10) -> List[Dict[str, str]]:
        prompt = f"""
        You are an AI tasked with testing comprehension. From the following context, generate {num_questions} question-and-answer pairs.

        Instructions:
        - Each question should test understanding of specific details from the context.
        - Each answer must be an **exact phrase or sentence copied verbatim from the context** — no paraphrasing or inference allowed.
        - Respond with only the JSON array. Do not include any explanation or text before or after.

        Context:
        {context}

        Output format is JSON with "question" and "answer" keys. Example:
        [
            {{
                "question": "What is the capital of France?",
                "answer": "The capital of France is Paris."
            }},
            ...
        ]
        """
        qa_text, _ = self.gemini.simple_prompt_run(prompt)
        try:
            # First, extract the array using regex (to skip any wrapping text)
            import re
            match = re.search(r"\[\s*{.*}\s*]", qa_text, re.DOTALL)
            if match:
                qa_array_str = match.group(0)
                qa_array = json.loads(qa_array_str)
                return qa_array
        except Exception as e:
            print(f"Parsing error: {e}")
            print("Raw model output:\n", qa_text)

        return []

    @staticmethod
    def load_questions(user_id: str) -> List[Dict[str, str]]:
        """
        Load questions from the QA repository.
        """
        qa = qa_repo.find_by_user_id(user_id=user_id)
        return qa

    

    
    