"""Provider-facing exceptions for YouTube API failures."""

from .providers.base import QuotaExceededError


class YouTubeProviderError(Exception):
    """Base error for safe, user-facing provider failures."""


class PrivateVideoError(YouTubeProviderError):
    """The requested video is private or unavailable."""


class VideoNotFoundError(YouTubeProviderError):
    """The requested video does not exist."""


class YouTubeQuotaExceededError(QuotaExceededError):
    """The YouTube API quota has been exceeded."""


class YouTubeSignupRequiredError(YouTubeProviderError):
    """The account must sign up for YouTube before this operation."""


class RateLimitExceededError(YouTubeProviderError):
    """The YouTube API rate limit has been exceeded."""


class ReauthorizationRequiredError(YouTubeProviderError):
    """The user must authorize the application again."""


class YouTubeRequestError(YouTubeProviderError):
    """An unspecified YouTube API request failure."""


QuotaExceededAPIError = YouTubeQuotaExceededError
