"""Pass ranked FR-1 results through MCP into a confirmed FR-5 playlist."""

import asyncio
import json
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def test_ranked_discovery_results_feed_playlist_via_mcp():
    repository = Path(__file__).resolve().parents[2]
    launch_with_fixtures = r"""
from youtube_mcp import video_discovery_tool
from youtube_mcp.providers.mock_provider import MockProvider

class FixtureProvider(MockProvider):
    def _build_videos(self):
        return [
            self.video("fixture0001", "Python functions", 120, "en"),
            self.video("fixture0002", "Python functions practice", 120, "en-US"),
            self.video("fixture0003", "Python functions full course", 720, "en"),
            self.video("fixture0004", "Lesson loops", 180, "en-GB"),
        ]

    @staticmethod
    def video(video_id, title, duration, language):
        return dict(id=video_id, title=title, description=title, duration_seconds=duration,
                    language=language, tags=[], channel_id="fixture-channel",
                    channel_title="Fixture channel", published_at="2024-01-01T00:00:00Z")

video_discovery_tool._authenticated_provider = FixtureProvider
from youtube_mcp import server
provider = FixtureProvider(quota_tracker=server._quota)
server._provider = lambda: provider
server.mcp.run(transport="stdio")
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
                assert tools["propose_playlist"].annotations.readOnlyHint is True
                assert tools["confirm_and_create_playlist"].annotations.readOnlyHint is False

                async def call(name, arguments):
                    response = await session.call_tool(name, arguments)
                    assert not response.isError, response.content
                    return response.structuredContent or json.loads(response.content[0].text)

                discovery = await call("find_similar_videos", {"video": "fixture0001"})
                ids = [video["video_id"] for video in discovery["results"]]
                assert set(ids) == {"fixture0002", "fixture0003"}
                constraints = dict(topic="Lesson", total_minutes=5, max_video_minutes=5, language="en")
                draft = await call("propose_playlist", dict(constraints, candidate_video_ids=ids))
                assert [video["id"] for video in draft["videos"]] == ["fixture0002", "fixture0004"]
                assert draft["total_duration_seconds"] == 300

                for arguments, message in [
                    (dict(constraints, candidate_video_ids=["bad"]), "pattern"),
                    (dict(constraints, topic="No matches"), "no_matches"),
                ]:
                    invalid = await session.call_tool("propose_playlist", arguments)
                    assert invalid.isError
                    assert message in invalid.content[0].text

                confirm = {"draft_id": draft["draft_id"]}
                status = await call("get_quota_status", {})
                for rejected in (False, "yes"):
                    refused = await session.call_tool(
                        "confirm_and_create_playlist", dict(confirm, confirmed=rejected)
                    )
                    assert refused.isError
                assert await call("get_quota_status", {}) == status

                created = await call("confirm_and_create_playlist", dict(confirm, confirmed=True))
                assert created == {"playlist_id": "mock-playlist-01", "video_count": 2}
                report = await call("get_engagement_report", {"sources": ["playlists"]})
                assert report["playlists"]["total_playlists"] == 1
                assert report["playlists"]["playlists"][0]["video_count"] == 2

    asyncio.run(asyncio.wait_for(check_server(), timeout=20))
