class ApplicationError(Exception):
    """A failure with a safe, stable message for the API boundary."""

    def __init__(self, status: int, code: str = "", message: str = "") -> None:
        super().__init__(message)
        self.status = status
        self.public_error = (code, message) if code else None
