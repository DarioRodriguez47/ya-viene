import asyncio

QUEUE_SIZE = 100


class Subscription:
    """The messages one client has yet to receive."""

    def __init__(self, line_id: str, size: int = QUEUE_SIZE) -> None:
        self.line_id = line_id
        self._messages: asyncio.Queue[str] = asyncio.Queue(size)
        self._overflowed = asyncio.Event()

    @property
    def overflowed(self) -> bool:
        return self._overflowed.is_set()

    def offer(self, message: str) -> bool:
        """False, and overflowed from then on, when the client is too far behind."""
        if self._messages.full():
            self._overflowed.set()
            return False
        self._messages.put_nowait(message)
        return True

    async def next_message(self) -> str:
        return await self._messages.get()

    async def wait_overflow(self) -> None:
        await self._overflowed.wait()
