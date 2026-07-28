from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from src.config import Config

_config = Config()
_bearer = HTTPBearer()


def create_token(username: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": username,
            "iat": now,
            "exp": now + timedelta(minutes=_config.JWT_EXPIRY_MIN),
        },
        _config.JWT_SECRET_KEY,
        algorithm=_config.JWT_ALGORITHM,
    )


def require_auth(
    creds: HTTPAuthorizationCredentials = Depends(_bearer),
) -> str:
    try:
        payload = jwt.decode(
            creds.credentials, _config.JWT_SECRET_KEY, algorithms=[_config.JWT_ALGORITHM]
        )
        username = payload.get("sub")
        if not username:
            raise HTTPException(401, "Invalid token payload")
        return username
    except JWTError as exc:
        raise HTTPException(401, f"Token error: {exc}") from exc
