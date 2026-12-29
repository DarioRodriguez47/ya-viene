class BacklogSaturatedError(Exception):
    def __init__(self) -> None:
        super().__init__("positions are waiting to be processed, retry later")


class QueueUnavailableError(Exception):
    def __init__(self) -> None:
        super().__init__("the position queue is unreachable, retry later")
