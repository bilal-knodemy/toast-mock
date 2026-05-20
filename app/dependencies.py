from fastapi import Depends, Header, HTTPException, status

from .auth.store import is_valid
from .config import Settings, get_settings


def require_auth(authorization: str = Header(...)) -> str:
    """Validates Bearer token. Returns raw token string."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid authorization header format")
    token = authorization.removeprefix("Bearer ")
    if not is_valid(token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token invalid or expired")
    return token


def require_restaurant_header(
    toast_restaurant_external_id: str = Header(..., alias="Toast-Restaurant-External-ID"),
) -> str:
    """Validates Toast-Restaurant-External-ID header is present."""
    return toast_restaurant_external_id


def get_granted_scopes(settings: Settings = Depends(get_settings)) -> set[str]:
    """Returns the set of OAuth2 scopes this mock server has been configured to grant."""
    return {s.strip() for s in settings.granted_scopes.split(",") if s.strip()}
