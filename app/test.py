from repository.users.user_repository import UserRepository
from services.rag.qa_generator import QAGenerator
from repository import get_index
from services.rag.fine_tuning.evaluation import evaluate_all_rag_models
from services.files import FilesVaultService
from services.storage.azure_storage import AzureBlobService
from repository.files_vault.files_vault_repository import FilesVaultRepository
from utils.agents.gemini_agent import GeminiAgent
from utils.agent_tools.tools import serper_search
from services.agent import GeneralAiService

# user_id = "686fe142638784c43fcf8449"

if __name__ == "__main__":
    user = UserRepository().get_by_id("686fe142638784c43fcf8449")
    agent = GeneralAiService()
    response = agent.run_agent(query="What are the achievements of Lionel Messi?",user=user)
    print("response:", response)
