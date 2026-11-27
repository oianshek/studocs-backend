from typing import Any, Optional

from fastapi import status


class ApplicationException(Exception):
    """Base class for all application-specific exceptions."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR

    def __init__(self, detail: str, payload: Optional[dict[str, Any]] = None):
        self.detail = detail
        self.payload = payload or {}
        super().__init__(detail)


class DatabaseErrorException(ApplicationException):
    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(self, error: str):
        idx = error.find("[SQL:")
        super().__init__(f"Database error: {error[:idx].strip() if idx != -1 else error}")


class EntityNotFoundException(ApplicationException):
    status_code = status.HTTP_404_NOT_FOUND

    def __init__(self, entity_name: str, entity_attr_name: str = "id", entity_attr_value: Any = ""):
        super().__init__(f"{entity_name} with {entity_attr_name}: {entity_attr_value} not found.")


class BadRequestException(ApplicationException):
    status_code = status.HTTP_400_BAD_REQUEST


class ConflictException(ApplicationException):
    status_code = status.HTTP_409_CONFLICT


class UnauthorizedException(ApplicationException):
    status_code = status.HTTP_401_UNAUTHORIZED


class InvalidCredentialsException(UnauthorizedException):
    def __init__(self):
        super().__init__("Invalid email or password")


class ForbiddenException(ApplicationException):
    status_code = status.HTTP_403_FORBIDDEN


class ConsentRequiredException(ForbiddenException):
    def __init__(self):
        super().__init__("Consent to personal data processing required")


class ValidationException(ApplicationException):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
