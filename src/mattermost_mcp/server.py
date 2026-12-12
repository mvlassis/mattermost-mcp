import logging
import os
from contextlib import asynccontextmanager
from typing import Any

from dotenv import load_dotenv
from mcp.server import MCPServer
from mcp.server.mcpserver import Context

from mattermost_mcp.client import MattermostClient

logger = logging.getLogger(__name__)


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
    user = await client.request("GET", f"users/username/{username.lstrip('@')}")
    return {"user_id": user["id"]}


@mcp.tool()
async def get_user(ctx: Context[MattermostClient, Any], user_id: str):
    """Get a user's username from their user ID."""
    client = ctx.request_context.lifespan_context
    user = await client.resolve_user(user_id)
    return user


@mcp.tool()
async def list_channels(ctx: Context[MattermostClient, Any]):
    """Get a list of all channels the `me` user is a member of."""
    client = ctx.request_context.lifespan_context
    my_id = (await client.my_user())["user_id"]
    channels = await client.request("GET", "users/me/channels")

    # Resolve Direct Messages
    for channel in channels:
        if channel["type"] == "D":
            ids = channel["name"].split("__")
            # Edge case: self-chat
            if ids[0] == ids[1]:
                other_user_id = ids[0]
            else:
                other_user_id = next(id for id in ids if id != my_id)
            user = await client.resolve_user(other_user_id)
            channel["display_name"] = user["username"]

    return [
        {
            "channel_id": c["id"],
            "team_id": c["team_id"],
            "display_name": c["display_name"],
            "type": c["type"],
        }
        for c in channels
    ]


@mcp.tool()
async def search_post(
    ctx: Context[MattermostClient, Any], terms: str, page: int = 0, per_page: int = 20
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
            "user_id": post["user_id"],
            "create_at": post["create_at"],
            "message": post["message"],
        }
        for pid in posts["order"]
        if (post := posts["posts"][pid])
    ]
