from typing import Any, Dict, List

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


# --- results and ordering -------------------------------------------------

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
    scores = [r.similarity_score for r in recommend_videos(provider, "python")]
    assert scores == sorted(scores, reverse=True)


def test_zero_similarity_candidates_are_dropped():
    provider = StubProvider([
        cand("c1", "Python tutorial", tags=["python"]),
        cand("c2", "Cooking pasta", tags=["cooking"], description="Pasta recipes."),
    ])
    ids = [r.video_id for r in recommend_videos(provider, "python")]
    assert "c2" not in ids
    assert "c1" in ids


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


# --- exclusion ------------------------------------------------------------

def test_liked_videos_excluded_by_default():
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


# --- sources --------------------------------------------------------------

def test_subscriptions_alone_can_recommend():
    # Mock subscriptions include the topic "Knowledge".
    provider = NoLikesProvider([
        cand("c1", "Knowledge lessons", tags=["knowledge"], description="knowledge"),
    ])
    results = recommend_videos(provider, "knowledge", sources=("subscriptions",))
    assert [r.video_id for r in results] == ["c1"]


def test_playlists_alone_can_recommend():
    provider = StubProvider([cand("c1", "Python tutorial", tags=["python"])])
    playlist_id = provider.create_playlist("Picks")
    provider.add_video_to_playlist(playlist_id, "mock-01")  # a python fixture video
    results = recommend_videos(provider, "python", sources=("playlists",))
    assert [r.video_id for r in results] == ["c1"]


def test_playlist_profile_drops_unrelated_candidate():
    provider = StubProvider([
        cand("c1", "Cooking pasta", tags=["cooking"], description="Pasta recipes."),
    ])
    playlist_id = provider.create_playlist("Picks")
    provider.add_video_to_playlist(playlist_id, "mock-01")
    assert recommend_videos(provider, "cooking", sources=("playlists",)) == []


def test_unknown_source_rejected():
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "python", sources=("history",))


def test_string_sources_rejected():
    # A bare string would otherwise be iterated character by character.
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "python", sources="likes")


def test_unknown_weight_key_rejected():
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "python", weights={"history": 1.0})


@pytest.mark.parametrize("bad", [0, -1.0, "2"])
def test_non_positive_weight_rejected(bad):
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "python", weights={"likes": bad})


# --- empty inputs ---------------------------------------------------------

def test_empty_profile_returns_empty_list():
    # No likes, and only likes are selected, so there is nothing to build a profile from.
    provider = NoLikesProvider([cand("c1", "Python tutorial", tags=["python"])])
    assert recommend_videos(provider, "python", sources=("likes",)) == []


def test_no_candidates_returns_empty_list():
    assert recommend_videos(StubProvider([]), "python") == []


def test_empty_query_rejected():
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "   ")


@pytest.mark.parametrize(
    "field, value",
    [
        ("top_n", 0),
        ("candidate_limit", 0),
        ("likes_limit", -1),
        ("subscriptions_limit", 0),
        ("max_playlists", 0),
        ("max_playlist_items", -5),
    ],
)
def test_non_positive_limits_rejected(field, value):
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "python", **{field: value})


def test_negative_min_score_rejected():
    with pytest.raises(ValueError):
        recommend_videos(MockProvider(), "python", min_score=-0.1)


# --- quota (TQ-6) ---------------------------------------------------------

def test_rejected_before_any_call_when_budget_too_small():
    tracker = QuotaTracker(daily_limit=50)
    provider = StubProvider([cand("c1", "Python tutorial", tags=["python"])], quota_tracker=tracker)
    with pytest.raises(QuotaExceededError):
        recommend_videos(provider, "python")
    assert tracker.current_usage == 0


def test_reservation_includes_videos_list_unit():
    # likes-only worst case: search 100 + videos.list 1 + likes page 1 = 102.
    # A budget of 101 must be refused before any call is made.
    tracker = QuotaTracker(daily_limit=101)
    provider = StubProvider([cand("c1", "Python tutorial", tags=["python"])], quota_tracker=tracker)
    with pytest.raises(QuotaExceededError):
        recommend_videos(provider, "python", sources=("likes",))
    assert tracker.current_usage == 0