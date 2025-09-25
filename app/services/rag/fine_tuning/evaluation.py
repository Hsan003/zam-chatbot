from operator import index
from repository import get_index
from repository.users.models.user import User
from services.files import FilesVaultService
from services.rag.fine_tuning.configs import rag_configs, RagModel
from services.rag.qa_generator import QAGenerator
from services.rag.fine_tuning.metrics import simple_relevancy_score, recall_metric, ndcg_score
from typing import Dict, Any
from pprint import pprint


async def evaluate_all_rag_models(user : User ):
    questions = QAGenerator.load_questions(user.get_id())
    results: Dict[RagModel, list[Dict[str, Any]]] = {}

    for model_name, config in rag_configs.items():
        print(f"🔍 Evaluating config: {model_name}")
        model_results = []
        text_contents = FilesVaultService.get_extracted_files_by_user(user.get_id())
        for item in text_contents:
            await FilesVaultService.chunk_and_embed(
                file=item["filename"],
                text=item["content"],
                unique_blob_path=f"{user.get_id()}/rag/{model_name}/{item['filename']}",
                blob_path=f"{user.get_id()}/rag/{model_name}/{item['filename']}",
                user=user,
                max_length=config["chunk_size"],
                overlap=config["overlap"],
                index_name=config["index_name"],
                dimension=config["dimension"]
            )
        for item in questions:
            question = item["question"]
            expected = item["answer"]
            print(f"Evaluating question: {question}")

            

            response = FilesVaultService.retrieve_text(
                index_name=config["index_name"],
                dimension=config["dimension"],
                query_text=question,
                top_k=config["top_k"],
                user=user,
                score_threshold=0.2
            )

            # Delete the index after retrieval
            # try:
            #     index = get_index("pinecone-openai-v3-small")
            #     index.delete(delete_all=True)
            # except Exception as e:
            #     print(f"Error deleting index: {e}")
            
            answer = response["text"] if response else "No relevant text found."

            score = simple_relevancy_score(answer, expected)
            recall = recall_metric(answer, expected)
            retrieved_chunks = response.get("chunks", [])
            relevancy_scores = [simple_relevancy_score(c["text"], expected) for c in retrieved_chunks]
            ndcg = ndcg_score(relevancy_scores)

            model_results.append({
                "question": question,
                "expected": expected,
                "answer": answer,
                "score": score,
                "recall": recall,
                "ndcg": ndcg
            })

        results[model_name] = model_results
        print(f"✅ Done: {model_name}\n")

    return results


