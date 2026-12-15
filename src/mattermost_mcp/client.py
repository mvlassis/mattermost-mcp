import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

CLIENT_TIMEOUT = 20.0


class MattermostClient:
    def __init__(self, url: str, token: str):
        logger.debug("Running __init__ for MattermostClient")
        self.http = httpx.AsyncClient(
            base_url=f"{url.rstrip('/')}/api/v4/",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=CLIENT_TIMEOUT,
        )
        self._my_user = None
        self._user_cache = {}
        self._username_to_id = {}
        self._channel_cache = {}

    async def request(self, method: str, endpoint: str, **kwargs) -> Any:
        """Simple wrapper for an HTTP request."""
        try:
            response = await self.http.request(
                method,
                endpoint.lstrip("/"),
                **kwargs,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise RuntimeError(f"Mattermost API error: HTTP {status}")

        except httpx.RequestError:
            raise RuntimeError("Could not connect to Mattermost")

    async def close(self):
        await self.http.aclose()

    async def my_user(self):
        """Cache own user."""
        if self._my_user is None:
            user = await self.request("GET", "users/me")
            self._my_user = {
                "user_id": user["id"],
                "username": user["username"],
                "nickname": user["nickname"],
                "first_name": user["first_name"],
                "last_name": user["last_name"],
            }
        return self._my_user

    async def resolve_user(self, user_id: str):
        """Get a user by its id. Uses caching."""
        if user_id in self._user_cache:
            # Cache hit
            return self._user_cache[user_id]
        # Cache miss
        user = await self.request("GET", f"users/{user_id}")
        return self._cache_user(user)

    async def resolve_username(self, username: str):
        """Get a user by username (without leading @). Uses caching."""
        username = username.lstrip("@")
        if username in self._username_to_id:
            return self._user_cache[self._username_to_id[username]]
        user = await self.request("GET", f"users/username/{username}")
        return self._cache_user(user)

    def _cache_user(self, user):
        result = {
            "user_id": user["id"],
            "username": user["username"],
            "nickname": user["nickname"],
            "first_name": user["first_name"],
            "last_name": user["last_name"],
        }
        self._user_cache[user["id"]] = result
        self._username_to_id[user["username"]] = user["id"]
        return result

    async def resolve_direct_channel_name(self, channel):
        """Resolves the channel name for direct messages."""
        if channel["type"] == "D":
            # Only operate on direct channels
            my_id = (await self.my_user())["user_id"]
            ids = channel["name"].split("__")
            # Edge case: self-chat
            if ids[0] == ids[1]:
                other_user_id = ids[0]
            else:
                other_user_id = next(id for id in ids if id != my_id)
            user = await self.resolve_user(other_user_id)
            channel["name"] = user["username"]
            channel["display_name"] = user["first_name"]
        return {
            "channel_id": channel["id"],
            "team_id": channel["team_id"],
            "channel_name": channel["name"],
            "display_name": channel["display_name"],
            "type": channel["type"],
        }

    async def resolve_channel(self, channel_id: str):
        """Get the channel name using a channel ID. Resolves DM channels. Uses caching."""
        if channel_id in self._channel_cache:
            # Cache hit
            return self._channel_cache[channel_id]
        # Cache miss
        channel = await self.request("GET", f"channels/{channel_id}")
        # Resolve Direct Messages
        channel = await self.resolve_direct_channel_name(channel)
        self._channel_cache[channel_id] = channel
        return channel
