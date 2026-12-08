"""Password checks and JWT access tokens. No I/O: the database lives elsewhere."""

from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import settings

_hasher = PasswordHasher()

# Checked when the username does not exist, so a wrong username takes as long
# as a wrong password and the response time does not reveal which usernames exist.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


def verify_password(password_hash: str | None, password: str) -> bool:
    """True if the password matches the hash. Pass None for an unknown user."""
    try:
        _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    # An unknown user never logs in, even if they guess the dummy password.
    return password_hash is not None


def create_access_token(user_id: int) -> str:
    """A signed JWT that says who the user is and expires after 30 minutes.

    It holds only the user id: the role, scopes and status are read from the
    database on every request, so a change (e.g. disabling the user) applies at once.
    """
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(claims, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def read_access_token(token: str) -> int | None:
    """Return the user id in a valid token, or None if it is tampered or expired."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            # Only our algorithm: a token saying "alg": "none" is refused.
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "iat", "exp"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
