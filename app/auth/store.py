import secrets
from datetime import datetime, timedelta, timezone

_active_tokens: dict[str, datetime] = {}


def issue_token(expires_in: int) -> str:
    """Issue a new token valid for `expires_in` seconds."""
    token = secrets.token_urlsafe(32)
    expiry = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    _active_tokens[token] = expiry
    return token


def is_valid(token: str) -> bool:
    """Return True if the token exists and has not expired."""
    expiry = _active_tokens.get(token)
    if expiry is None:
        return False
    if datetime.now(timezone.utc) > expiry:
        del _active_tokens[token]
        return False
    return True


def revoke_all() -> None:
    """Remove all active tokens. Used in tests to reset state between runs."""
    _active_tokens.clear()
