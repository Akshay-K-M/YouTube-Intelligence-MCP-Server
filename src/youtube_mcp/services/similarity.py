import math
import re
from typing import Dict, List, Set


class SimilarityScorer:
    def __init__(self):
        # Basic English stop words to filter out noise
        self.stop_words: Set[str] = {
            "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
            "has", "have", "how", "i", "in", "is", "it", "its", "of", "on",
            "or", "that", "the", "this", "to", "was", "we", "were", "what",
            "when", "where", "which", "who", "why", "will", "with", "you",
            "your", "our", "my", "me", "do", "does", "did", "not", "can",
            "just", "about", "into", "out", "up", "over", "so", "than",
            "then", "them", "they", "their", "these", "those", "more", "most",
            "video", "videos", "channel", "subscribe", "like", "comment",
            "share", "watch", "new", "full", "official"
        }

    def clean_and_tokenize(self, text: str) -> List[str]:
        """Lowercases text, removes special characters, and filters stop words."""
        text = text.lower()
        words = re.findall(r"\b[a-z0-9]+\b", text)
        return [w for w in words if w not in self.stop_words]

    def compute_tf(self, tokens: List[str]) -> Dict[str, float]:
        """Calculates Term Frequency (TF) normalized by total document length."""
        total_tokens = len(tokens)
        if total_tokens == 0:
            return {}

        tf_dict: Dict[str, float] = {}
        for token in tokens:
            tf_dict[token] = tf_dict.get(token, 0.0) + 1.0

        for token in tf_dict:
            tf_dict[token] /= total_tokens

        return tf_dict

    def compute_idf(self, corpus_tokens: List[List[str]]) -> Dict[str, float]:
        """Calculates Inverse Document Frequency (IDF) for a collection of documents."""
        num_docs = len(corpus_tokens)
        if num_docs == 0:
            return {}

        all_words = set(w for doc in corpus_tokens for w in doc)
        idf_dict: Dict[str, float] = {}

        for word in all_words:
            doc_count = sum(1 for doc in corpus_tokens if word in doc)
            idf_dict[word] = math.log((1 + num_docs) / (1 + doc_count)) + 1.0

        return idf_dict

    def compute_cosine_similarity(
        self,
        tf1: Dict[str, float],
        tf2: Dict[str, float],
        idf: Dict[str, float]
    ) -> float:
        """Computes Cosine Similarity given two TF dictionaries and shared IDF weights."""
        vocabulary = set(tf1.keys()).union(set(tf2.keys()))

        if not vocabulary:
            return 0.0

        vec1 = [tf1.get(token, 0.0) * idf.get(token, 0.0) for token in vocabulary]
        vec2 = [tf2.get(token, 0.0) * idf.get(token, 0.0) for token in vocabulary]

        dot_product = sum(v1 * v2 for v1, v2 in zip(vec1, vec2))
        magnitude1 = math.sqrt(sum(v1 ** 2 for v1 in vec1))
        magnitude2 = math.sqrt(sum(v2 ** 2 for v2 in vec2))

        if magnitude1 == 0.0 or magnitude2 == 0.0:
            return 0.0

        similarity = dot_product / (magnitude1 * magnitude2)
        return min(1.0, max(0.0, similarity))

    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Pipeline method to compute similarity between two raw text inputs."""
        tokens1 = self.clean_and_tokenize(text1)
        tokens2 = self.clean_and_tokenize(text2)

        if not tokens1 or not tokens2:
            return 0.0

        tf1 = self.compute_tf(tokens1)
        tf2 = self.compute_tf(tokens2)
        idf = self.compute_idf([tokens1, tokens2])

        return self.compute_cosine_similarity(tf1, tf2, idf)