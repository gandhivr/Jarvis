"""Application exceptions."""


class JarvisError(Exception):
    code: str = "JARVIS_ERROR"

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(JarvisError):
    code = "NOT_FOUND"


class ValidationError(JarvisError):
    code = "VALIDATION_ERROR"


class OfflineError(JarvisError):
    code = "OFFLINE"


class ProviderError(JarvisError):
    code = "PROVIDER_ERROR"
