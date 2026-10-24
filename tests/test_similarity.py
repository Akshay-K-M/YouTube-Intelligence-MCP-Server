import pytest
from src.youtube_mcp.services.similarity import SimilarityScorer


def test_similarity_identical_texts():
    scorer = SimilarityScorer()
    text = "Python FastAPI and React Native tutorial"
    score = scorer.calculate_similarity(text, text)
    assert pytest.approx(score, 0.01) == 1.0


def test_similarity_unrelated_texts():
    scorer = SimilarityScorer()
    text1 = "Python machine learning models"
    text2 = "Baking chocolate cake recipes"
    score = scorer.calculate_similarity(text1, text2)
    assert score == 0.0


def test_similarity_partial_match():
    scorer = SimilarityScorer()
    text1 = "React Native mobile app development"
    text2 = "React Native Expo navigation guide"
    score = scorer.calculate_similarity(text1, text2)
    assert 0.1 < score < 1.0


def test_similarity_empty_string():
    scorer = SimilarityScorer()
    score = scorer.calculate_similarity("", "Python coding")
    assert score == 0.0