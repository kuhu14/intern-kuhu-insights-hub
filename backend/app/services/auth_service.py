"""Login rules: check the password, the account status and the failure limit."""

from app.config import settings
from app.errors import AuthError
from app.rate_limit import LoginRateLimiter
from app.repositories.user_repository import UserRecord, UserRepository
from app.security import create_access_token, verify_password

# One message for an unknown username and a wrong password, so an attacker
# cannot use the login form to find out which usernames exist.
INVALID_CREDENTIALS = "Incorrect username or password."

# Shared by every request in this API process.
login_limiter = LoginRateLimiter(
    settings.login_max_failures, settings.login_window_seconds
)


class AuthService:
    def __init__(self, users: UserRepository, limiter: LoginRateLimiter) -> None:
        self._users = users
        self._limiter = limiter

    def login(self, username: str, password: str) -> str:
        """Return an access token, or raise AuthError (401, 403 or 429)."""
        key = username.strip().lower()

        # Too many recent failures: refuse before even checking the password,
        # so a correct guess during the lockout does not get through either.
        wait = self._limiter.retry_after(key)
        if wait:
            raise AuthError(
                429,
                "TOO_MANY_ATTEMPTS",
                f"Too many failed logins. Try again in {wait} seconds.",
                headers={"Retry-After": str(wait)},
            )

        user = self._users.get_by_username(key)
        # Always run the slow hash check, even for an unknown user (see security.py).
        if not verify_password(user.password_hash if user else None, password):
            self._limiter.record_failure(key)
            raise AuthError(
                401,
                "INVALID_CREDENTIALS",
                INVALID_CREDENTIALS,
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Only after the right password, so this does not reveal anything
        # to someone guessing.
        if not user.is_active:
            raise AuthError(403, "ACCOUNT_DISABLED", "This account is disabled.")

        self._limiter.reset(key)
        return create_access_token(user.user_id)

    def user_from_token(self, user_id: int | None) -> UserRecord:
        """The user a valid token belongs to, read fresh from the database."""
        user = self._users.get_by_id(user_id) if user_id is not None else None
        if user is None:
            raise AuthError(
                401,
                "NOT_AUTHENTICATED",
                "Log in again: the token is missing, invalid or expired.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            # Disabling a user stops their existing tokens straight away.
            raise AuthError(403, "ACCOUNT_DISABLED", "This account is disabled.")
        return user
