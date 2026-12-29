"""Password checks and JWT access tokens. No I/O: the database lives elsewhere."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import settings

_hasher = PasswordHasher()

# Checked when the username does not exist, so a wrong username takes as long
# as a wrong password and the response time does not reveal which usernames exist.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


def hash_password(password: str) -> str:
    """An Argon2id hash of the password, the only form that is ever stored."""
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    """True if the password matches the hash. Pass None for an unknown user."""
    try:
        _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    # An unknown user never logs in, even if they guess the dummy password.
    return password_hash is not None


@dataclass(frozen=True)
class AccessToken:
    """What a valid token says: who the user is and their token_version then."""

    user_id: int
    token_version: int


def create_access_token(user_id: int, token_version: int) -> str:
    """A signed JWT that says who the user is and expires after 30 minutes.

    It holds the user id and the user's token_version. The role, scopes and
    status are read from the database on every request, so a change applies at
    once; and any change raises token_version (migration 0005), so the token
    stops working and the user has to log in again.
    """
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "ver": token_version,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(claims, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def read_access_token(token: str) -> AccessToken | None:
    """What a valid token says, or None if it is tampered, expired or too old
    (made before token versions, so without "ver")."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            # Only our algorithm: a token saying "alg": "none" is refused.
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "ver", "iat", "exp"]},
        )
        return AccessToken(int(claims["sub"]), int(claims["ver"]))
    except (jwt.InvalidTokenError, TypeError, ValueError):
        return None
