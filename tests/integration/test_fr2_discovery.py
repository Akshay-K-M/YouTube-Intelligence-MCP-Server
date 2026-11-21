"""Verify channel discovery over MCP and against mocked YouTube API responses."""

import asyncio
from pathlib import Path
import sys
from unittest.mock import Mock

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import pytest

from youtube_mcp.providers import youtube_provider
from youtube_mcp.providers.base import QuotaExceededError, QuotaTracker
from youtube_mcp.providers.youtube_provider import ChannelNotFound, RealYouTubeProvider
from youtube_mcp.services.channel_discovery import (
    ChannelDiscovery,
    InvalidChannelInput,
    parse_channel_reference,
)


SEED_ID = "UC" + "a" * 22
SIMILAR_ID = "UC" + "b" * 22
OTHER_ID = "UC" + "c" * 22
PRIVATE_ID = "UC" + "d" * 22


@pytest.mark.parametrize(("reference", "lookup"), [
    (SEED_ID, ("id", SEED_ID)),
    (f"https://www.youtube.com/channel/{SEED_ID}/videos", ("id", SEED_ID)),
    ("@PythonLab", ("forHandle", "@pythonlab")),
    ("youtube.com/@PythonLab?si=abc", ("forHandle", "@pythonlab")),
    ("/@%E7%8C%AB", ("forHandle", "@猫")),
    ("https://youtube.com/user/PythonLab", ("forUsername", "PythonLab")),
])
def test_fr2_accepts_channel_references(reference, lookup):
    assert parse_channel_reference(reference) == lookup


@pytest.mark.parametrize(("reference", "limit"), [
    ("https://youtube.com.example.org/@pythonlab", 10),
    ("https://youtube.com/watch?v=fixture0001", 10),
    ("@bad handle", 10),
    ("@x", 10),
    ("UCshort", 10),
    ("@pythonlab", 26),
])
def test_fr2_rejects_invalid_arguments_before_api_calls(reference, limit):
    factory = Mock()
    with pytest.raises(InvalidChannelInput, match="invalid_input"):
        ChannelDiscovery(factory).find_similar_channels(reference, limit)
    factory.assert_not_called()


def test_fr2_rejects_insufficient_quota_before_api_calls():
    factory = Mock()
    service = ChannelDiscovery(factory, QuotaTracker(daily_limit=217))
    with pytest.raises(QuotaExceededError):
        service.find_similar_channels("@pythonlab")
    factory.assert_not_called()


def _channel(channel_id, title, *, hidden=False, privacy="public"):
    return {
        "id": channel_id,
        "snippet": {"title": title, "customUrl": "@pythonlab" if channel_id == SEED_ID else ""},
        "statistics": {"subscriberCount": "100", "hiddenSubscriberCount": hidden},
        "status": {"privacyStatus": privacy},
        "brandingSettings": {"channel": {"keywords": '"python functions" coding'}},
        "topicDetails": {"topicCategories": ["https://en.wikipedia.org/wiki/Technology"]},
        "contentDetails": {"relatedPlaylists": {"uploads": "uploads-" + channel_id}},
    }


def test_fr2_provider_uses_channel_search_batched_details_and_public_uploads(monkeypatch):
    client = Mock()
    monkeypatch.setattr(youtube_provider.oauth, "get_credentials", Mock())
    monkeypatch.setattr(youtube_provider, "build", Mock(return_value=client))
    channels_list = client.channels.return_value.list
    channels_list.return_value.execute.side_effect = [
        {"items": [_channel(SEED_ID, "Python Lab")]},
        {"items": [
            _channel(SIMILAR_ID, "Python Functions", hidden=True),
            _channel(PRIVATE_ID, "Hidden channel", privacy="private"),
        ]},
        {"items": [_channel(PRIVATE_ID, "Hidden channel", privacy="private")]},
    ]
    search_list = client.search.return_value.list
    search_list.return_value.execute.return_value = {
        "items": [{"id": {"channelId": channel_id}} for channel_id in
                  (SEED_ID, SIMILAR_ID, PRIVATE_ID)]
    }
    uploads_list = client.playlistItems.return_value.list
    uploads_list.return_value.execute.return_value = {"items": [
        {"snippet": {"title": "Python functions"}, "status": {"privacyStatus": "public"}},
        {"snippet": {"title": "Private Python course"}, "status": {"privacyStatus": "private"}},
    ]}

    discovery = ChannelDiscovery(RealYouTubeProvider)
    result = discovery.find_similar_channels("@PythonLab")
    assert channels_list.call_args_list[0].kwargs["forHandle"] == "@pythonlab"
    assert channels_list.call_args_list[1].kwargs["id"] == f"{SIMILAR_ID},{PRIVATE_ID}"
    assert search_list.call_count == 2
    assert all(call.kwargs["type"] == "channel" for call in search_list.call_args_list)
    assert result["count"] == 1
    assert result["results"][0]["subscribers"] is None
    assert result["results"][0]["score_breakdown"]["recent_uploads"] == 0.15
    assert result["quota_spent"] == 204
    assert uploads_list.call_count == 2

    cached = discovery.find_similar_channels("https://youtube.com/@pythonlab", limit=1)
    assert cached["results"] == result["results"]
    assert cached["quota_spent"] == 0
    assert search_list.call_count == 2

    with pytest.raises(ChannelNotFound):
        discovery.find_similar_channels(PRIVATE_ID)
    assert search_list.call_count == 2


def test_fr2_via_mcp():
    repository = Path(__file__).resolve().parents[2]
    launch_with_fixtures = r"""
import runpy
from youtube_mcp import video_discovery_tool
from youtube_mcp.providers.youtube_provider import ChannelMetadata, ChannelNotFound

seed = ChannelMetadata("UC" + "a" * 22, "Python Functions", handle="@pythonlab",
                       keywords=("python",))
similar = ChannelMetadata("UC" + "b" * 22, "Python\x00 Functions Practice",
                          keywords=("python",))
unrelated = ChannelMetadata("UC" + "c" * 22, "Blues Guitar")

class FixtureProvider:
    def __init__(self, quota):
        self.quota = quota

    def get_channel(self, by, value):
        if (by, value) != ("forHandle", "@pythonlab"):
            raise ChannelNotFound()
        self.quota.consume_quota("read_list")
        return seed

    def search_channels(self, query):
        self.quota.consume_quota("search")
        return [unrelated.channel_id, seed.channel_id, similar.channel_id, similar.channel_id]

    def get_channels(self, channel_ids):
        self.quota.consume_quota("read_list")
        return [unrelated, similar]

video_discovery_tool._authenticated_provider = FixtureProvider
runpy.run_module("youtube_mcp.server", run_name="__main__")
"""
    server = StdioServerParameters(
        command=sys.executable,
        args=["-c", launch_with_fixtures],
        cwd=repository,
        env={"PYTHONPATH": str(repository / "src")},
    )

    async def check_server():
        async with stdio_client(server) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = {tool.name: tool for tool in (await session.list_tools()).tools}
                assert {
                    "find_similar_channels", "find_similar_videos",
                    "propose_playlist", "confirm_and_create_playlist",
                } <= tools.keys()
                assert tools["find_similar_channels"].annotations.readOnlyHint
                call = await session.call_tool("find_similar_channels", {"channel": "@pythonlab"})
                assert not call.isError
                data = call.structuredContent
                assert data["seed"]["channel_id"] == SEED_ID
                assert data["count"] == 2
                assert [result["channel_id"] for result in data["results"]] == [SIMILAR_ID, OTHER_ID]
                assert data["results"][0]["title"] == "Python Functions Practice"
                assert data["results"][0]["score"] > data["results"][1]["score"]
                assert data["results"][0]["rank"] == 1
                assert data["results"][0]["url"] == f"https://www.youtube.com/channel/{SIMILAR_ID}"
                assert "untrusted" in data["notice"]

                limited = await session.call_tool(
                    "find_similar_channels", {"channel": "/@pythonlab", "limit": 1}
                )
                assert not limited.isError
                assert limited.structuredContent["count"] == 1
                assert limited.structuredContent["quota_spent"] == 0

                for argument, tag in [("bad-channel", "invalid_input"), ("@missing", "not_found")]:
                    error = await session.call_tool("find_similar_channels", {"channel": argument})
                    assert error.isError
                    assert tag in error.content[0].text

    asyncio.run(asyncio.wait_for(check_server(), timeout=20))
