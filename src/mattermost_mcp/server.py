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

    logger.warning(f"Mattermost URL: {url}")
    logger.warning(f"Mattermost Token: {token}")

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
    user = await client.request("GET", "users/me")
    return {"id": user["id"], "username": user["username"]}


@mcp.tool()
async def get_team_id(ctx: Context[MattermostClient, Any], name: str):
    client = ctx.request_context.lifespan_context
    teams = await client.request("GET", "users/me/teams")
    # Get the first occurence
    team_id = next(team["id"] for team in teams if team["name"] == name)
    return {"id": team_id}


@mcp.tool()
async def get_user_id(ctx: Context[MattermostClient, Any], username: str):
    """Get a user's ID from their username (without the leading @)."""
    client = ctx.request_context.lifespan_context
    user = await client.request("GET", f"users/username/{username.lstrip('@')}")
    return {"id": user["id"], "username": user["username"]}


@mcp.tool()
async def get_user_name(ctx: Context[MattermostClient, Any], user_id: str):
    """Get a user's username from their user ID."""
    client = ctx.request_context.lifespan_context
    user = await client.request("GET", f"users/{user_id}")
    return {"id": user["id"], "username": user["username"]}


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
