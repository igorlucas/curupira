from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from jwt import InvalidTokenError


class JWTTokenService:
    """Adaptador de emissão e validação de tokens JWT."""

    def __init__(self, secret_key: str, algorithm: str = "HS256", expire_minutes: int = 60) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expire_minutes = expire_minutes

    def create_access_token(self, user_id: UUID) -> str:
        now = datetime.now(UTC)
        payload = {
            "sub": str(user_id),
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=self._expire_minutes)).timestamp()),
        }
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def decode_subject(self, token: str) -> UUID | None:
        try:
            payload = jwt.decode(token, self._secret_key, algorithms=[self._algorithm])
            sub = payload.get("sub")
            return UUID(sub) if sub else None
        except (InvalidTokenError, ValueError):
            return None
