from fastapi import APIRouter, Depends, Form, HTTPException, status

from ..config import Settings, get_settings
from .schemas import TokenResponse
from .store import issue_token

router = APIRouter()


@router.post("/authentication/v1/oauth/token", response_model=TokenResponse)
def get_token(
    grant_type: str = Form(...),
    client_id: str = Form(...),
    client_secret: str = Form(...),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    """OAuth2 client credentials token endpoint.

    Accepts application/x-www-form-urlencoded (matching the real Toast API).
    """
    if grant_type != "client_credentials":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "unsupported_grant_type")
    if client_id != settings.client_id or client_secret != settings.client_secret:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_client")
    token = issue_token(settings.token_expires_in)
    return TokenResponse(access_token=token, expires_in=settings.token_expires_in)
