"""Exercise FR-1 through the stdio server with an offline provider."""

import asyncio
from pathlib import Path
import sys
from unittest.mock import Mock

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import pytest

from youtube_mcp.exceptions import PrivateVideoError
from youtube_mcp.providers.base import QuotaExceededError, QuotaTracker
from youtube_mcp.services.video_discovery import VideoDiscovery, parse_video_id
from youtube_mcp.video_discovery_tool import DiscoveryYouTubeProvider


@pytest.mark.parametrize("video", [
    "fixture0001",
    "youtube.com/watch?v=fixture0001",
    "https://youtu.be/fixture0001?t=90",
    "https://m.youtube.com/shorts/fixture0001",
    "https://www.youtube.com/embed/fixture0001",
])
def test_fr1_accepts_video_ids_and_urls(video):
    assert parse_video_id(video) == "fixture0001"


@pytest.mark.parametrize("video", [
    "bad",
    "https://youtube.com.example.org/watch?v=fixture0001",
    "https://youtube.com/watch?v=fixture0001&v=fixture0002",
])
def test_fr1_rejects_invalid_input_before_constructing_provider(video):
    factory = Mock()
    with pytest.raises(ValueError, match="invalid_input"):
        VideoDiscovery(factory).find_similar_videos(video)
    factory.assert_not_called()


def test_fr1_preflights_the_whole_workflow_before_constructing_provider():
    factory = Mock()
    discovery = VideoDiscovery(factory, QuotaTracker(daily_limit=202))
    with pytest.raises(QuotaExceededError):
        discovery.find_similar_videos("fixture0001")
    factory.assert_not_called()


def test_fr1_rejects_private_seed_even_when_oauth_can_read_it(monkeypatch):
    from youtube_mcp.providers import youtube_provider

    client = Mock()
    videos = client.videos.return_value
    videos.list.return_value.execute.return_value = {
        "items": [{"id": "fixture0001", "status": {"privacyStatus": "private"}}]
    }
    monkeypatch.setattr(youtube_provider.oauth, "get_credentials", Mock())
    monkeypatch.setattr(youtube_provider, "build", Mock(return_value=client))

    discovery = VideoDiscovery(DiscoveryYouTubeProvider)
    with pytest.raises(PrivateVideoError):
        discovery.find_similar_videos("fixture0001")

    videos.list.assert_called_once_with(part="snippet,contentDetails,status", id="fixture0001")
    client.search.assert_not_called()


def test_fr1_via_mcp():
    repository = Path(__file__).resolve().parents[2]
    launch_with_fixtures = r"""
import runpy
from youtube_mcp import video_discovery_tool
from youtube_mcp.exceptions import PrivateVideoError, RateLimitExceededError
from youtube_mcp.providers.mock_provider import MockProvider

class FixtureProvider(MockProvider):
    def get_video(self, video_id):
        if video_id == "fixture9998":
            raise PrivateVideoError()
        if video_id == "fixture9997":
            raise RateLimitExceededError()
        return super().get_video(video_id)

    def _build_videos(self):
        return [
            dict(id="fixture0001", title="Python functions", description="python tutorial",
                 tags=["python"], duration_seconds=120, language="en", category_id="27"),
            dict(id="fixture0002", title="Python functions practice", description="python tutorial",
                 tags=["python"], duration_seconds=150, language="en-US", category_id="27"),
            dict(id="fixture0003", title="Python packaging", description="python distribution",
                 duration_seconds=60, language="en", category_id="27", channel_title="One\u0000 Two"),
            dict(id="fixture0004", title="Python functions long class", description="python tutorial",
                 tags=["python"], duration_seconds=600, language="en", category_id="27"),
            dict(id="fixture0005", title="Python funciones", description="python tutorial",
                 duration_seconds=120, language="es", category_id="27"),
        ]

video_discovery_tool._authenticated_provider = FixtureProvider
runpy.run_module("youtube_mcp.server", run_name="__main__")
"""
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-c", launch_with_fixtures],
        cwd=repository,
        env={"PYTHONPATH": str(repository / "src")},
    )

    async def check_server():
        async with stdio_client(parameters) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = {tool.name: tool for tool in (await session.list_tools()).tools}
                assert tools["find_similar_videos"].annotations.readOnlyHint
                assert {"propose_playlist", "confirm_and_create_playlist"} <= tools.keys()

                arguments = {
                    "video": "https://youtu.be/fixture0001",
                    "language": "en",
                    "max_duration_minutes": 3,
                }
                call = await session.call_tool("find_similar_videos", arguments)
                assert not call.isError
                data = call.structuredContent
                assert data["count"] == 2
                assert data["quota_spent"] == 201
                assert [item["video_id"] for item in data["results"]] == ["fixture0002", "fixture0003"]
                assert [item["rank"] for item in data["results"]] == [1, 2]
                assert data["results"][0]["score"] > data["results"][1]["score"]
                assert data["results"][1]["channel"] == "One Two"
                assert data["results"][1]["score_breakdown"]["tags"] == 0
                assert "untrusted" in data["notice"]

                repeat = await session.call_tool("find_similar_videos", dict(arguments, limit=1))
                assert not repeat.isError
                assert repeat.structuredContent["quota_spent"] == 0
                assert repeat.structuredContent["count"] == 1

                for video, error in [
                    ("invalid", "invalid_input"),
                    ("fixture9999", "not_found"),
                    ("fixture9998", "not_found"),
                    ("fixture9997", "rateLimited"),
                ]:
                    failed = await session.call_tool("find_similar_videos", {"video": video})
                    assert failed.isError
                    assert error in failed.content[0].text

    asyncio.run(asyncio.wait_for(check_server(), timeout=20))
