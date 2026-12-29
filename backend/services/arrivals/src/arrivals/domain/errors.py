class UnknownRouteError(LookupError):
    """A movement names a line and direction the model has no stops for."""

    def __init__(self, line_id: str, direction: str) -> None:
        super().__init__(f"unknown route: {line_id} {direction}")
