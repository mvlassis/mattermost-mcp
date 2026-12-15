import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Any

from dotenv import load_dotenv
from mcp.server import MCPServer
from mcp.server.mcpserver import Context

from mattermost_mcp.client import MattermostClient

logger = logging.getLogger(__name__)


def ms_to_datetime(ms: int) -> datetime:
    """Convert a Mattermost millisecond timestamp to an aware datetime.

    The timezone comes from the MATTERMOST_TIMEZONE env var (IANA name,
    e.g. "Europe/Athens"), defaulting to UTC.
    """
    tz = ZoneInfo(os.environ.get("MATTERMOST_TIMEZONE", "UTC"))
    return datetime.fromtimestamp(ms / 1000, tz=tz)


@asynccontextmanager
async def server_lifespan(_server: MCPServer):
    load_dotenv()
    url = os.environ["MATTERMOST_URL"]
    token = os.environ["MATTERMOST_TOKEN"]

    client = MattermostClient(
        url=url,
        token=token,
    )
    try:
        yield client
    finally:
        await client.close()


mcp = MCPServer("mattermost", lifespan=server_lifespan)


@mcp.tool()
async def get_me(ctx: Context[MattermostClient, Any]):
    """Return the current user."""
    client = ctx.request_context.lifespan_context
    return await client.my_user()


@mcp.tool()
async def get_team_id(ctx: Context[MattermostClient, Any], name: str):
    client = ctx.request_context.lifespan_context
    teams = await client.request("GET", "users/me/teams")
    # Get the first occurence
    team_id = next(team["id"] for team in teams if team["name"] == name)
    return {"team_id": team_id}


@mcp.tool()
async def get_user_id(ctx: Context[MattermostClient, Any], username: str):
    """Get a user's ID from their username (without the leading @)."""
    client = ctx.request_context.lifespan_context
    user = await client.resolve_username(username)
    return {"user_id": user["user_id"]}


@mcp.tool()
async def get_user(ctx: Context[MattermostClient, Any], user_id: str):
    """Get a user's username from their user ID."""
    client = ctx.request_context.lifespan_context
    user = await client.resolve_user(user_id)
    return user


@mcp.tool()
async def get_channel(ctx: Context[MattermostClient, Any], channel_id: str):
    """Get a channel from their channel ID."""
    client = ctx.request_context.lifespan_context
    channel = await client.resolve_channel(channel_id)
    return channel


@mcp.tool()
async def list_channels(ctx: Context[MattermostClient, Any]):
    """Get a list of all channels the `me` user is a member of."""
    client = ctx.request_context.lifespan_context
    channels = await client.request("GET", "users/me/channels")

    return [await client.resolve_channel(channel["id"]) for channel in channels]


@mcp.tool()
async def get_channel_by_name(
    ctx: Context[MattermostClient, Any], team_name: str, channel_name: str
):
    """Get a public/private channel by its URL name (e.g. `town-square`) within a team.

    For direct messages use `get_direct_channel` instead.
    """
    client = ctx.request_context.lifespan_context
    channel = await client.request(
        "GET", f"teams/name/{team_name}/channels/name/{channel_name}"
    )
    return await client.resolve_channel(channel["id"])


@mcp.tool()
async def get_direct_channel(ctx: Context[MattermostClient, Any], username: str):
    """Get the existing direct message channel with a user, by username.

    Read-only: it never creates a channel. Raises an error if there is no DM yet.
    """
    client = ctx.request_context.lifespan_context
    my_id = (await client.my_user())["user_id"]
    user = await client.resolve_username(username)
    names = {f"{my_id}__{user['user_id']}", f"{user['user_id']}__{my_id}"}
    channels = await client.request("GET", "users/me/channels")
    for channel in channels:
        if channel["type"] == "D" and channel["name"] in names:
            return await client.resolve_channel(channel["id"])
    raise ValueError(f"No direct message channel with {username} exists")


## Posts
@mcp.tool()
async def get_channel_posts(
    ctx: Context[MattermostClient, Any],
    channel_id: str,
    page: int = 0,
    per_page: int = 30,
):
    """Get posts from a channel ID, newest first. `page` is 0-indexed."""
    client = ctx.request_context.lifespan_context
    posts = await client.request(
        "GET",
        f"channels/{channel_id}/posts",
        params={"page": page, "per_page": per_page},
    )
    return [
        {
            "id": post["id"],
            "channel_id": post["channel_id"],
            "channel_name": (await client.resolve_channel(post["channel_id"]))[
                "channel_name"
            ],
            "display_name": (await client.resolve_channel(post["channel_id"]))[
                "display_name"
            ],
            "user_id": await client.resolve_user(post["user_id"]),
            "create_at": ms_to_datetime(post["create_at"]).isoformat(),
            "message": post["message"],
        }
        for pid in posts["order"]
        if (post := posts["posts"][pid])
    ]


@mcp.tool()
async def search_post(
    ctx: Context[MattermostClient, Any], terms: str, page: int = 0, per_page: int = 30
):
    client = ctx.request_context.lifespan_context
    # Only available in Mattermost v10+
    posts = await client.request(
        "POST",
        "posts/search",
        json={"terms": terms, "page": page, "per_page": per_page},
    )
    return [
        {
            "id": post["id"],
            "channel_id": post["channel_id"],
            "channel_name": (await client.resolve_channel(post["channel_id"]))[
                "channel_name"
            ],
            "display_name": (await client.resolve_channel(post["channel_id"]))[
                "display_name"
            ],
            "user_id": await client.resolve_user(post["user_id"]),
            "create_at": ms_to_datetime(post["create_at"]).isoformat(),
            "message": post["message"],
        }
        for pid in posts["order"]
        if (post := posts["posts"][pid])
    ]
