"""Verify that the real FastMCP server starts and registers its tools over stdio."""

import asyncio
import os
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def test_mcp_bootstrap_over_stdio():
    repository = Path(__file__).resolve().parents[2]
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "youtube_mcp.server"],
        cwd=repository,
        env={"PYTHONPATH": os.fspath(repository / "src")},
    )

    async def check_server():
        async with stdio_client(server) as (read, write):
            async with ClientSession(read, write) as session:
                initialized = await session.initialize()
                assert initialized.serverInfo.name == "YouTube Intelligence"

                tools = await session.list_tools()
                assert {"propose_playlist", "confirm_and_create_playlist"} <= {
                    tool.name for tool in tools.tools
                }

    asyncio.run(asyncio.wait_for(check_server(), timeout=20))
