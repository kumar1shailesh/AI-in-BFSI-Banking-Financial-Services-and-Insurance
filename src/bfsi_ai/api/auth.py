from __future__ import annotations

import hmac

from fastapi import Header, HTTPException, status

from bfsi_ai.config import settings


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if settings.disable_auth:
        return
    expected = settings.bfsi_api_key
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="BFSI_API_KEY is not set on the server.",
        )
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Api-Key.",
        )
