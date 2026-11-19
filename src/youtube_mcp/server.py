"""FastMCP tools for video discovery and the playlist workflow."""

from typing import Optional

try:
    from mcp.server.fastmcp import FastMCP
except ModuleNotFoundError:  # pragma: no cover - exercised only without MCP installed.
    register_video_discovery = None

    class FastMCP:  # type: ignore[no-redef]
        """Small import-time fallback for environments without the MCP package."""

        def __init__(self, name: str):
            self.name = name

        def tool(self, **_: object):
            # Leaves tool functions importable when the optional MCP package is absent.
            return lambda function: function

        def run(self) -> None:
            # Reports the missing optional server dependency when launched directly.
            raise RuntimeError("Install the MCP package to run this server.")
else:
    from .video_discovery_tool import register_video_discovery

from .providers.youtube_provider import RealYouTubeProvider
from .services.playlist import PlaylistConstraints, build_draft_playlist, confirm_and_create

mcp = FastMCP("YouTube Intelligence")
if register_video_discovery is not None:
    register_video_discovery(mcp)


def _provider() -> RealYouTubeProvider:
    # Creates the default real YouTube provider for one tool invocation.
    return RealYouTubeProvider()


@mcp.tool()
def propose_playlist(
    topic: str,
    total_minutes: int,
    max_video_minutes: int,
    language: Optional[str] = None,
) -> dict:
    # Validates playlist limits and returns a write-free draft.
    constraints = PlaylistConstraints(
        topic=topic,
        total_duration_seconds=total_minutes * 60,
        max_video_seconds=max_video_minutes * 60,
        language=language,
    )
    return build_draft_playlist(_provider(), constraints)


@mcp.tool()
def confirm_and_create_playlist(draft_id: str, confirmed: bool) -> dict:
    # Creates a real playlist only after the user's explicit approval.
    return confirm_and_create(_provider(), draft_id, confirmed)


if __name__ == "__main__":
    mcp.run()
