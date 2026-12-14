class ValidationError(ValueError):
    """Raised when input fails a business or data rule."""


class NotFoundError(LookupError):
    """Raised when a record does not exist."""
