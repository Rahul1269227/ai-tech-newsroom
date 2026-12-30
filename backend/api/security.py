"""
Access control for private API actions.

Private actions need the ADMIN_API_KEY value in an X-API-Key header.
If ADMIN_API_KEY is not set (or is too short), private actions stay off.
"""
import hmac
from typing import Optional

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from config.settings import settings

MIN_KEY_LENGTH = 32

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def _matches(given: str, expected: Optional[str]) -> bool:
    if not expected or len(expected) < MIN_KEY_LENGTH:
        return False
    return hmac.compare_digest(given.encode(), expected.encode())


def is_admin(api_key: Optional[str] = Security(api_key_header)) -> bool:
    """True with a valid key, False with none. A wrong key is refused."""
    if not api_key:
        return False
    if not _matches(api_key, settings.ADMIN_API_KEY):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")
    return True


def require_admin(api_key: Optional[str] = Security(api_key_header)) -> None:
    """Dependency for actions that only the owner may use."""
    if not settings.ADMIN_API_KEY or len(settings.ADMIN_API_KEY) < MIN_KEY_LENGTH:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            f"Private actions are off: set ADMIN_API_KEY ({MIN_KEY_LENGTH}+ characters)",
        )
    if not is_admin(api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "API key required")
