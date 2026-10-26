from typing import Any, Dict, List, Optional

import pytest

from youtube_mcp.providers.base import QuotaExceededError, QuotaTracker
from youtube_mcp.providers.mock_provider import MockProvider
from youtube_mcp.schemas import RecommendationResult
from youtube_mcp.services.recommendations import recommend_videos


def cand(video_id, title, tags=(), description="", channel="Channel"):
    return {
        "id": video_id,
        "title": title,
        "description": description,
        "duration_seconds": 600,
        "language": "en",
        "channel_id": f"UC-{video_id}",
        "channel_title": channel,
        "published_at": "2024-01-01T00:00:00+00:00",
        "category_id": "27",
        "tags": list(tags),
    }


class StubProvider(MockProvider):
    """MockProvider whose search returns the candidates a test supplies."""

    def __init__(self, candidates: List[Dict[str, Any]], **kwargs):
        super().__init__(**kwargs)
        self._candidates = candidates

    def search_videos(self, query: str, max_results: int = 25):
        self.quota_tracker.check_budget("search")
        self.quota_tracker.consume_quota("search")
        return [dict(c) for c in self._candidates][:max_results]


class NoLikesProvider(StubProvider):
    def get_user_likes(self, max_results: int = 50) -> Dict[str, Any]:
        return {"items": []}


def test_returns_recommendation_result_models():
    provider = StubProvider([cand("c1", "Python tutorial", tags=["python"])])
    results = recommend_videos(provider, "python")
    assert results
    assert all(isinstance(r, RecommendationResult) for r in results)


def test_results_sorted_by_score_descending():
    provider = StubProvider([
        cand("c1", "Python tutorial", tags=["python"]),
        cand("c2", "Python fixture deterministic python", tags=["python", "fixture"]),
        cand("c3", "Python", tags=["python"]),
    ])
    results = recommend_videos(provider, "python")
    scores = [r.similarity_score for r in results]
    assert scores == sorted(scores, reverse=True)


def test_zero_similarity_candidates_are_dropped():
    provider = StubProvider([
        cand("c1", "Python tutorial", tags=["python"]),
        cand("c2", "Cooking pasta", tags=["cooking"], description="Pasta recipes."),
    ])
    ids = [r.video_id for r in recommend_videos(provider, "python")]
    assert "c2" not in ids
    assert "c1" in ids


def test_already_liked_videos_are_excluded_by_default():
    # mock-01 is in the user's likes, so it must not be recommended back.
    provider = StubProvider([
        cand("mock-01", "Python fixture video 1", tags=["python", "fixture"]),
        cand("c1", "Python tutorial", tags=["python"]),
    ])
    ids = [r.video_id for r in recommend_videos(provider, "python")]
    assert "mock-01" not in ids


def test_liked_videos_kept_when_exclude_liked_is_false():
    provider = StubProvider([
        cand("mock-01", "Python fixture video 1", tags=["python", "fixture"]),
    ])
    ids = [r.video_id for r in recommend_videos(provider, "python", exclude_liked=False)]
    assert ids == ["mock-01"]


def test_top_n_limits_results():
    provider = StubProvider([
        cand(f"c{i}", "Python tutorial", tags=["python"]) for i in range(5)
    ])
    assert len(recommend_videos(provider, "python", top_n=2)) == 2


def test_min_score_filters_weak_matches():
    provider = StubProvider([cand("c1", "Python tutorial", tags=["python"])])
    assert recommend_videos(provider, "python", min_score=0.99) == []


def test_reason_names_shared_terms():
    provider = StubProvider([cand("c1", "Python tutorial", tags=["python"])])
    reason = recommend_videos(provider, "python")[0].recommendation_reason
    assert "python" in reason


def test_no_likes_returns_empty_list():
    provider = NoLikesProvider([cand("c1", "Python tutorial", tags=["python"])])
    assert recommend_videos(provider, "python") == []


def test_no_candidates_returns_empty_list():
    assert recommend_videos(StubProvider([]), "python") == []


def test_empty_query_rejected():
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "   ")


@pytest.mark.parametrize("field, value", [("top_n", 0), ("candidate_limit", 0), ("likes_limit", -1)])
def test_non_positive_limits_rejected(field, value):
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "python", **{field: value})


def test_negative_min_score_rejected():
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "python", min_score=-0.1)


def test_rejected_before_any_call_when_budget_too_small():
    # Search alone costs 100 units, so a budget of 50 must be refused up front.
    tracker = QuotaTracker(daily_limit=50)
    provider = StubProvider([cand("c1", "Python tutorial", tags=["python"])], quota_tracker=tracker)
    with pytest.raises(QuotaExceededError):
        recommend_videos(provider, "python")
    assert tracker.current_usage == 0