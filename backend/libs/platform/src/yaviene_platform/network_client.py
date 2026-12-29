import logging

import httpx
from pydantic import TypeAdapter

from yaviene_platform.clock import Clock, SystemClock
from yaviene_platform.network import Line, LineDirection, Stop

__all__ = ["Line", "LineDirection", "NetworkClient", "Stop"]

_LINE = TypeAdapter(Line)
_logger = logging.getLogger(__name__)


class NetworkClient:
    def __init__(
        self,
        base_url: str,
        *,
        clock: Clock | None = None,
        retry_seconds: float = 1.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url
        self._clock = clock or SystemClock()
        self._retry_seconds = retry_seconds
        self._transport = transport

    async def load(self) -> tuple[Line, ...]:
        """Fetch every line, waiting for the service for as long as it takes."""
        async with httpx.AsyncClient(base_url=self._base_url, transport=self._transport) as client:
            while True:
                try:
                    return await self._fetch(client)
                except httpx.HTTPError as error:
                    _logger.warning("network service unavailable: %s", error)
                    await self._clock.sleep(self._retry_seconds)

    async def _fetch(self, client: httpx.AsyncClient) -> tuple[Line, ...]:
        summaries = (await client.get("v1/lines")).raise_for_status().json()
        responses = [
            (await client.get(f"v1/lines/{summary['id']}")).raise_for_status()
            for summary in summaries
        ]
        return tuple(_LINE.validate_json(response.content) for response in responses)
