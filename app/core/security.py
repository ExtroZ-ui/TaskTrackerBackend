from datetime import UTC, datetime, timedelta
from functools import lru_cache

import bcrypt
import jwt

from app.config import jwt_secret

TOKEN_MINUTES = 30
ALGORITHM = "HS256"
ISSUER = "task-tracker"


def hash_password(password: str) -> str:
    encoded = password.encode("utf-8")
    if len(password) < 12 or len(encoded) > 72 or "\x00" in password:
        raise ValueError("Пароль должен содержать от 12 символов и занимать до 72 байт UTF-8.")
    return bcrypt.hashpw(encoded, bcrypt.gensalt(rounds=12)).decode("ascii")


@lru_cache(maxsize=1)
def dummy_hash() -> str:
    return hash_password("placeholder-for-password-verification")


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        encoded = password.encode("utf-8")
        if not encoded or len(encoded) > 72 or b"\x00" in encoded:
            return False
        has_password = bool(password_hash and password_hash.startswith(("$2b$", "$2a$", "$2y$")))
        matched = bcrypt.checkpw(encoded, (password_hash if has_password else dummy_hash()).encode("ascii"))
        return has_password and matched
    except (ValueError, UnicodeError):
        return False


def create_access_token(user_id: int) -> str:
    now = datetime.now(UTC)
    return jwt.encode({
        "sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=TOKEN_MINUTES), "iss": ISSUER,
    }, jwt_secret(), algorithm=ALGORITHM)


def read_access_token(token: str) -> int:
    return int(jwt.decode(
        token, jwt_secret(), algorithms=[ALGORITHM], issuer=ISSUER,
        options={"require": ["sub", "iat", "exp", "iss"]},
    )["sub"])
