"""Personalized video recommendations (FR-3)"""

from typing import Dict, List, Optional, Sequence, Tuple

from ..providers.base import BaseYouTubeProvider, QuotaExceededError
from ..schemas import RecommendationResult, VideoMetadata
from .analytics import video_metadata_from_provider
from .engagement import (
    ALL_SOURCES,
    SOURCE_LIKES,
    SOURCE_PLAYLISTS,
    SOURCE_SUBSCRIPTIONS,
    estimate_quota,
)
from .similarity import SimilarityScorer

DEFAULT_TOP_N = 10
DEFAULT_CANDIDATES = 25
DEFAULT_LIKES = 50
DEFAULT_SUBSCRIPTIONS = 200
DEFAULT_PLAYLISTS = 5
DEFAULT_PLAYLIST_ITEMS = 50
MAX_REASON_TERMS = 3
SEARCH_UNITS = 100
VIDEOS_LIST_UNITS = 1

# Likes are the strongest signal. Playlists are deliberate choices. Subscriptions are broad.
DEFAULT_WEIGHTS: Dict[str, float] = {
    SOURCE_LIKES: 1.0,
    SOURCE_PLAYLISTS: 0.75,
    SOURCE_SUBSCRIPTIONS: 0.5,
}


def _check_positive(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _check_sources(sources: Sequence[str]) -> None:
    if isinstance(sources, str) or not sources or set(sources) - set(ALL_SOURCES):
        raise ValueError(f"sources must be a non-empty list drawn from {ALL_SOURCES}")


def _resolve_weights(
    weights: Optional[Dict[str, float]], sources: Sequence[str]
) -> Dict[str, float]:
    merged = dict(DEFAULT_WEIGHTS)
    for name, value in (weights or {}).items():
        if name not in DEFAULT_WEIGHTS:
            raise ValueError(f"unknown weight '{name}'")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(f"weight for {name} must be a positive number")
        merged[name] = float(value)
    return {source: merged[source] for source in sources}


def _video_text(video: VideoMetadata) -> str:
    # Titles, tags, and descriptions carry the topic signal.
    return " ".join([video.title, " ".join(video.tags), video.description or ""])


def _reserve_quota(
    provider: BaseYouTubeProvider,
    sources: Sequence[str],
    max_likes: int,
    max_subscriptions: int,
    max_playlists: int,
    max_playlist_items: int,
) -> int:
    # Worst case for everything this request could spend. Checked before any call.
    tracker = provider.quota_tracker
    needed = (
        tracker.estimate_cost("search", 1)
        + tracker.estimate_cost("read_list", VIDEOS_LIST_UNITS)
        + estimate_quota(sources, max_likes, max_subscriptions, max_playlists, max_playlist_items)
    )
    remaining = tracker.get_remaining_quota()
    if needed > remaining:
        raise QuotaExceededError(
            f"Recommendation needs up to {needed} units; {remaining} remain."
        )
    return needed


def _fetch_likes(provider: BaseYouTubeProvider, limit: int) -> List[VideoMetadata]:
    items = provider.get_user_likes(max_results=limit)["items"]
    return [video_metadata_from_provider(item) for item in items]


def _fetch_subscription_texts(provider: BaseYouTubeProvider, limit: int) -> List[str]:
    texts: List[str] = []
    for item in provider.get_user_subscriptions(max_results=limit)["items"]:
        topics = " ".join(item.get("categories", []))
        texts.append(f"{item.get('channel_title', '')} {topics}")
    return texts


def _fetch_playlist_texts(
    provider: BaseYouTubeProvider, max_playlists: int, max_items: int
) -> List[str]:
    texts: List[str] = []
    for playlist in provider.get_user_playlists(max_results=max_playlists)["items"]:
        for raw in provider.get_playlist_videos(playlist["id"], max_items=max_items):
            texts.append(_video_text(video_metadata_from_provider(raw)))
    return texts


def _build_profile(
    scorer: SimilarityScorer,
    source_texts: Dict[str, List[str]],
    weights: Dict[str, float],
) -> Tuple[List[str], Dict[str, float]]:
    # Each source gets its own term frequencies. They are combined as a weighted
    # average, so a heavily weighted source dominates without hiding the others.
    all_tokens: List[str] = []
    weighted: Dict[str, float] = {}
    total_weight = 0.0
    for source, texts in source_texts.items():
        tokens: List[str] = []
        for text in texts:
            tokens.extend(scorer.clean_and_tokenize(text))
        if not tokens:
            continue
        all_tokens.extend(tokens)
        weight = weights[source]
        total_weight += weight
        for term, frequency in scorer.compute_tf(tokens).items():
            weighted[term] = weighted.get(term, 0.0) + weight * frequency
    if total_weight == 0.0:
        return [], {}
    profile_tf = {term: value / total_weight for term, value in weighted.items()}
    return all_tokens, profile_tf


def _reason(
    profile_tf: Dict[str, float],
    candidate_tf: Dict[str, float],
    idf: Dict[str, float],
) -> str:
    # Names the shared terms that contributed most to the score.
    shared = set(profile_tf) & set(candidate_tf)
    if not shared:
        return "Matches the topic query but shares no terms with your profile."
    ranked = sorted(
        shared,
        key=lambda term: (-profile_tf[term] * candidate_tf[term] * idf.get(term, 0.0), term),
    )[:MAX_REASON_TERMS]
    return "Shares terms with your profile: " + ", ".join(ranked) + "."


def recommend_videos(
    provider: BaseYouTubeProvider,
    query: str,
    top_n: int = DEFAULT_TOP_N,
    candidate_limit: int = DEFAULT_CANDIDATES,
    likes_limit: int = DEFAULT_LIKES,
    subscriptions_limit: int = DEFAULT_SUBSCRIPTIONS,
    max_playlists: int = DEFAULT_PLAYLISTS,
    max_playlist_items: int = DEFAULT_PLAYLIST_ITEMS,
    sources: Sequence[str] = ALL_SOURCES,
    weights: Optional[Dict[str, float]] = None,
    exclude_liked: bool = True,
    min_score: float = 0.0,
    scorer: Optional[SimilarityScorer] = None,
) -> List[RecommendationResult]:
    """Returns candidates for `query`, ranked by similarity to the user's profile."""
    if not query or not query.strip():
        raise ValueError("query must be a non-empty string")
    _check_positive("top_n", top_n)
    _check_positive("candidate_limit", candidate_limit)
    _check_positive("likes_limit", likes_limit)
    _check_positive("subscriptions_limit", subscriptions_limit)
    _check_positive("max_playlists", max_playlists)
    _check_positive("max_playlist_items", max_playlist_items)
    if min_score < 0:
        raise ValueError("min_score must be zero or greater")
    _check_sources(sources)
    weights = _resolve_weights(weights, sources)

    scorer = scorer or SimilarityScorer()
    _reserve_quota(
        provider, sources, likes_limit, subscriptions_limit, max_playlists, max_playlist_items
    )

    liked: List[VideoMetadata] = []
    source_texts: Dict[str, List[str]] = {}
    if SOURCE_LIKES in sources:
        liked = _fetch_likes(provider, likes_limit)
        source_texts[SOURCE_LIKES] = [_video_text(video) for video in liked]
    if SOURCE_SUBSCRIPTIONS in sources:
        source_texts[SOURCE_SUBSCRIPTIONS] = _fetch_subscription_texts(
            provider, subscriptions_limit
        )
    if SOURCE_PLAYLISTS in sources:
        source_texts[SOURCE_PLAYLISTS] = _fetch_playlist_texts(
            provider, max_playlists, max_playlist_items
        )

    profile_tokens, profile_tf = _build_profile(scorer, source_texts, weights)
    if not profile_tokens:
        return []

    liked_ids = {video.video_id for video in liked}
    candidates = [
        video_metadata_from_provider(item)
        for item in provider.search_videos(query, max_results=candidate_limit)
    ]
    if exclude_liked:
        candidates = [video for video in candidates if video.video_id not in liked_ids]
    if not candidates:
        return []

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