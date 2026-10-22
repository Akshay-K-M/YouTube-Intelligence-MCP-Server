import pytest
from datetime import date, timedelta
from youtube_mcp.providers.base import QuotaTracker, QuotaExceededError


def test_quota_tracker_initialization():
    tracker = QuotaTracker(daily_limit=10000)
    assert tracker.get_remaining_quota() == 10000


def test_quota_consumption():
    tracker = QuotaTracker(daily_limit=10000)
    tracker.consume_quota("search", 1)
    assert tracker.current_usage == 100
    assert tracker.get_remaining_quota() == 9900


def test_quota_exceeded():
    tracker = QuotaTracker(daily_limit=100)
    tracker.consume_quota("search", 1)
    with pytest.raises(QuotaExceededError):
        tracker.check_budget("read_list", 1)


def test_quota_reset_on_new_day():
    tracker = QuotaTracker(daily_limit=10000)
    tracker.consume_quota("search", 1)
    assert tracker.get_remaining_quota() == 9900

    tracker.last_reset_date = date.today() - timedelta(days=1)

    assert tracker.get_remaining_quota() == 10000
    assert tracker.current_usage == 0