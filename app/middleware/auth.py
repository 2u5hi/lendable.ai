import json
import time

import httpx
import jwt
from fastapi import Header, HTTPException
from jwt.algorithms import RSAAlgorithm

from app.config import settings

_jwks: dict | None = None
_jwks_ts: float = 0


def _get_jwks() -> dict:
    global _jwks, _jwks_ts
    if _jwks is None or time.time() - _jwks_ts > 300:
        if not settings.clerk_jwks_url:
            raise HTTPException(status_code=500, detail="CLERK_JWKS_URL not configured")
        r = httpx.get(settings.clerk_jwks_url, timeout=5)
        r.raise_for_status()
        _jwks = r.json()
        _jwks_ts = time.time()
    return _jwks


def _verify_clerk_jwt(token: str) -> str:
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    jwks = _get_jwks()
    for key_data in jwks.get("keys", []):
        if key_data.get("kid") == kid:
            public_key = RSAAlgorithm.from_jwk(json.dumps(key_data))
            payload = jwt.decode(
                token,
                public_key,
                algorithms=["RS256"],
                options={"verify_aud": False},
                leeway=30,
            )
            return payload["sub"]
    raise HTTPException(status_code=401, detail="Token signing key not found")


def get_current_user(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> str:
    """Returns user_id. Accepts Clerk JWT or API key (dev fallback)."""
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
        try:
            return _verify_clerk_jwt(token)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=401, detail=f"Invalid token: {e}")

    # Dev fallback — API key maps to a fixed user_id
    if x_api_key and x_api_key == settings.api_key:
        return "dev"

    raise HTTPException(status_code=401, detail="Not authenticated")


# Kept for routes that only need auth, not user_id
def require_api_key(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    get_current_user(authorization, x_api_key)
