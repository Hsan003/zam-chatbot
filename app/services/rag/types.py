class RAGConfiguration:
    name: str
    top_k: int
    dimensions: int
    embed_model: str

class EvaluationResult:
    config: RAGConfiguration
    recall: float
    relevancy_score: float
    ndcg_score: float
    correct: int
    total: int