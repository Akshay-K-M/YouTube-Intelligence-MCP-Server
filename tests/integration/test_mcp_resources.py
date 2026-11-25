"""Read server resources over MCP without using real YouTube credentials."""

import asyncio
import json
from pathlib import Path
import sys

from mcp import ClientSession, McpError, StdioServerParameters
from mcp.client.stdio import stdio_client
import pytest


def test_resources_and_quota_through_mcp():
    repository = Path(__file__).resolve().parents[2]
    launch = r"""
import runpy
from youtube_mcp import mcp_resources, video_discovery_tool
from youtube_mcp.providers.mock_provider import MockProvider
from youtube_mcp.providers.youtube_provider import ChannelMetadata

class FixtureProvider(MockProvider):
    def _build_videos(self):
        return [{
            "id": "fixture0001", "title": "Python\x00 Tutorial",
            "description": "Fixture description", "duration_seconds": 60,
        }]

    def get_channel(self, by, value):
        assert by == "id"
        self.quota_tracker.consume_quota("read_list")
        return ChannelMetadata(value, "Python\x00 Channel", subscribers=100)

mcp_resources._authenticated_provider = FixtureProvider
video_discovery_tool._authenticated_provider = FixtureProvider
runpy.run_module("youtube_mcp.server", run_name="__main__")
"""
    server = StdioServerParameters(
        command=sys.executable,
        args=["-c", launch],
        cwd=repository,
        env={"PYTHONPATH": str(repository / "src")},
    )

    async def check():
        async with stdio_client(server) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                resources = {str(item.uri) for item in (await session.list_resources()).resources}
                assert {"ytmcp://docs/tools", "ytmcp://docs/srs", "ytmcp://quota"} <= resources
                templates = (await session.list_resource_templates()).resourceTemplates
                assert {item.uriTemplate for item in templates} == {
                    "ytmcp://video/{video_id}", "ytmcp://channel/{channel_id}"
                }

                async def read_text(uri):
                    resource = (await session.read_resource(uri)).contents[0]
                    return resource.text

                assert "find_similar_videos" in await read_text("ytmcp://docs/tools")
                assert "Software Requirements Specification" in await read_text("ytmcp://docs/srs")
                before = json.loads(await read_text("ytmcp://quota"))
                with pytest.raises(McpError, match="invalid_input"):
                    await read_text("ytmcp://video/bad")
                with pytest.raises(McpError, match="not_found"):
                    await read_text("ytmcp://video/fixture9999")
                assert json.loads(await read_text("ytmcp://quota")) == before

                video = json.loads(await read_text("ytmcp://video/fixture0001"))
                channel = json.loads(await read_text("ytmcp://channel/UC" + "a" * 22))
                assert video["title"] == "Python Tutorial"
                assert channel["title"] == "Python Channel"
                assert "untrusted" in video["notice"] and "untrusted" in channel["notice"]

                quota = await session.call_tool("get_quota_status", {})
                assert not quota.isError
                assert quota.structuredContent == json.loads(await read_text("ytmcp://quota"))
                assert quota.structuredContent["spent"] == before["spent"] + 2
                assert quota.structuredContent["remaining"] == before["remaining"] - 2

                discovery = await session.call_tool("find_similar_videos", {"video": "fixture0001"})
                assert not discovery.isError
                discovery_spend = discovery.structuredContent["quota_spent"]
                assert discovery_spend > 0
                after = json.loads(await read_text("ytmcp://quota"))
                assert after["spent"] == quota.structuredContent["spent"] + discovery_spend

    asyncio.run(asyncio.wait_for(check(), timeout=20))
