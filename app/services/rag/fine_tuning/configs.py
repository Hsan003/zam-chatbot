from enum import Enum
from typing import Dict, Any

class RagModel(str, Enum):
    VOYAGE_AI = "voyage_ai_2"
    OPENAI_V3_LARGE = "openai_v3_large"
    OPENAI_V3_SMALL = "openai_v3_small"

rag_configs: Dict[RagModel, Dict[str, Any]] = {
    # RagModel.VOYAGE_AI: {
    #     "index_name": "pinecone-voyage-ai",
    #     "dimension": 1024,
    #     "top_k": 5,
    #     "chunk_size": 500,
    #     "overlap": 50
    # },
    # RagModel.OPENAI_V3_LARGE: {
    #     "index_name": "pinecone-openai-v3-large",
    #     "dimension": 3072,
    #     "top_k": 5,
    #     "chunk_size": 500,
    #     "overlap": 50
    # },
    RagModel.OPENAI_V3_SMALL: {
        "index_name": "pinecone-openai-v3-small",
        "dimension": 1536,
        "top_k": 5,
        "chunk_size": 200,
        "overlap": 20
    }
}
