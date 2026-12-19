"""Application errors with user-facing messages (Spanish, shown as-is by the CLI and the UI)."""


class ErrorApp(Exception):
    """Base class: str(error) is a clear message, safe to show without a traceback."""


class BaseDatosError(ErrorApp):
    """The database is unreachable or the schema is missing."""


class ProveedorError(ErrorApp):
    """The LLM or embeddings provider is unreachable or returned an unusable response."""


class DatosError(ErrorApp):
    """Raw data is missing or unreadable."""
