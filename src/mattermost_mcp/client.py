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

    async def request(self, method: str, endpoint: str, **kwargs) -> Any:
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
