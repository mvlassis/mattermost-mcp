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
        """Uses caching."""
        if user_id in self._user_cache:
            # Cache hit
            return self._user_cache[user_id]
        # Cache miss
        user = await self.request("GET", f"users/{user_id}")
        result = {
            "username": user["username"],
            "nickname": user["nickname"],
            "first_name": user["first_name"],
            "last_name": user["last_name"],
        }
        self._user_cache[user_id] = result
        return result
