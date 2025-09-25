from sklearn.metrics import precision_score, recall_score
from difflib import SequenceMatcher
from typing import Tuple
import numpy as np

def simple_relevancy_score(predicted: str, expected: str) -> float:
    return SequenceMatcher(None, predicted.lower(), expected.lower()).ratio()

import re

def normalize(text: str) -> set:
    # Lowercase, remove punctuation, and split into tokens
    text = re.sub(r"[^\w\s]", "", text.lower())
    return set(text.split())

def recall_metric(predicted: str, expected: str) -> float:
    pred_tokens = normalize(predicted)
    exp_tokens = normalize(expected)
    if not exp_tokens:
        return 0.0
    return len(pred_tokens & exp_tokens) / len(exp_tokens)

def ndcg_score(relevancy_scores: list[float]) -> float:
    if not relevancy_scores:
        return 0.0
    dcg = sum(score / np.log2(idx + 2) for idx, score in enumerate(relevancy_scores))
    ideal = sorted(relevancy_scores, reverse=True)
    ideal_dcg = sum(score / np.log2(idx + 2) for idx, score in enumerate(ideal))
    return dcg / ideal_dcg if ideal_dcg > 0 else 0.0
