"""Personalized video recommendations from liked history and a topic query. """

import math
from typing import Any, Dict, List, Optional, Sequence

from ..providers.base import BaseYouTubeProvider, QuotaExceededError
from ..schemas import RecommendationResult, VideoMetadata
from .analytics import video_metadata_from_provider
from .similarity import SimilarityScorer

PAGE_SIZE = 50
DEFAULT_TOP_N = 10
DEFAULT_CANDIDATES = 25
DEFAULT_LIKES = 50
MAX_REASON_TERMS = 3


def _check_positive(name: str, value: int) -> None:
    if not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _video_text(video: VideoMetadata) -> str:
    # Titles, tags, and descriptions carry the topic signal.
    return " ".join([video.title, " ".join(video.tags), video.description or ""])


def _reserve_quota(provider: BaseYouTubeProvider, likes_limit: int) -> None:
    # Worst case: one search plus every page of the likes fetch.
    tracker = provider.quota_tracker
    read_pages = math.ceil(likes_limit / PAGE_SIZE)
    needed = tracker.estimate_cost("search") + tracker.estimate_cost("read_list", read_pages)
    remaining = tracker.get_remaining_quota()
    if needed > remaining:
        raise QuotaExceededError(
            f"Recommendation needs up to {needed} units; {remaining} remain."
        )


def _reason(
    profile_tf: Dict[str, float],
    candidate_tf: Dict[str, float],
    idf: Dict[str, float],
) -> str:
    # Names the shared terms that contributed most to the score.
    shared = set(profile_tf) & set(candidate_tf)
    if not shared:
        return "Matches the topic query but shares no terms with your liked videos."
    ranked = sorted(
        shared,
        key=lambda term: (-profile_tf[term] * candidate_tf[term] * idf.get(term, 0.0), term),
    )[:MAX_REASON_TERMS]
    return "Shares terms with your liked videos: " + ", ".join(ranked) + "."


def recommend_videos(
    provider: BaseYouTubeProvider,
    query: str,
    top_n: int = DEFAULT_TOP_N,
    candidate_limit: int = DEFAULT_CANDIDATES,
    likes_limit: int = DEFAULT_LIKES,
    exclude_liked: bool = True,
    min_score: float = 0.0,
    scorer: Optional[SimilarityScorer] = None,
) -> List[RecommendationResult]:
    """Returns candidate videos for `query`, ranked by similarity to the user's likes."""
    if not query or not query.strip():
        raise ValueError("query must be a non-empty string")
    _check_positive("top_n", top_n)
    _check_positive("candidate_limit", candidate_limit)
    _check_positive("likes_limit", likes_limit)
    if min_score < 0:
        raise ValueError("min_score must be zero or greater")

    scorer = scorer or SimilarityScorer()
    _reserve_quota(provider, likes_limit)

    likes = [
        video_metadata_from_provider(item)
        for item in provider.get_user_likes(max_results=likes_limit)["items"]
    ]
    if not likes:
        return []

    liked_ids = {video.video_id for video in likes}
    candidates = [
        video_metadata_from_provider(item)
        for item in provider.search_videos(query, max_results=candidate_limit)
    ]
    if exclude_liked:
        candidates = [video for video in candidates if video.video_id not in liked_ids]
    if not candidates:
        return []

    # One preference profile from all liked videos.
    profile_tokens: List[str] = []
    for video in likes:
        profile_tokens.extend(scorer.clean_and_tokenize(_video_text(video)))
    profile_tf = scorer.compute_tf(profile_tokens)

    candidate_tokens = [scorer.clean_and_tokenize(_video_text(v)) for v in candidates]
    # IDF is computed over the profile and candidates together.
    idf = scorer.compute_idf([profile_tokens] + candidate_tokens)

    results: List[RecommendationResult] = []
    for video, tokens in zip(candidates, candidate_tokens):
        candidate_tf = scorer.compute_tf(tokens)
        score = scorer.compute_cosine_similarity(profile_tf, candidate_tf, idf)
        if score <= min_score:
            continue
        results.append(
            RecommendationResult(
                video_id=video.video_id,
                title=video.title,
                channel_title=video.channel_title,
                similarity_score=round(score, 4),
                recommendation_reason=_reason(profile_tf, candidate_tf, idf),
            )
        )

    results.sort(key=lambda result: -result.similarity_score)
    return results[:top_n]