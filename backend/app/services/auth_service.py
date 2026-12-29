"""Login rules: check the password, the account status and the failure limit.
Registration rules: who may create an account, and what it may do at first."""

import logging

from app.config import settings
from app.errors import AuthError
from app.rate_limit import LoginRateLimiter
from app.repositories.user_repository import UserRecord, UserRepository
from app.security import (
    AccessToken,
    create_access_token,
    hash_password,
    verify_password,
)

logger = logging.getLogger(__name__)

# One message for an unknown username and a wrong password, so an attacker
# cannot use the login form to find out which usernames exist.
INVALID_CREDENTIALS = "Incorrect username or password."

# Shared by every request in this API process.
login_limiter = LoginRateLimiter(
    settings.login_max_failures, settings.login_window_seconds
)
# Counts every sign-up attempt per client address, successful or not.
register_limiter = LoginRateLimiter(
    settings.register_max_per_window, settings.register_window_seconds
)

ALREADY_REGISTERED = "That username or email is already registered."


def _refuse_inactive(user: UserRecord) -> None:
    """403 for an account that may not use the app (yet)."""
    if user.status == "pending":
        raise AuthError(
            403,
            "ACCOUNT_PENDING",
            "This account is waiting for an admin to approve it.",
        )
    if not user.is_active:
        raise AuthError(403, "ACCOUNT_DISABLED", "This account is disabled.")


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        limiter: LoginRateLimiter,
        signup_limiter: LoginRateLimiter | None = None,
    ) -> None:
        self._users = users
        self._limiter = limiter
        self._signup_limiter = signup_limiter or register_limiter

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
        _refuse_inactive(user)

        self._limiter.reset(key)
        return create_access_token(user.user_id, user.token_version)

    def user_from_token(self, token: AccessToken | None) -> UserRecord:
        """The user a valid token belongs to, read fresh from the database."""
        user = self._users.get_by_id(token.user_id) if token is not None else None
        if user is None:
            raise AuthError(
                401,
                "NOT_AUTHENTICATED",
                "Log in again: the token is missing, invalid or expired.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        # Disabling a user stops their existing tokens straight away.
        _refuse_inactive(user)
        if token.token_version != user.token_version:
            # The user or their role changed after this token was made (see
            # migration 0005): log them out, so they start again with the new
            # role and scope.
            raise AuthError(
                401,
                "NOT_AUTHENTICATED",
                "Log in again: your account or role was changed.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return user

    def register(
        self,
        username: str,
        full_name: str,
        email: str,
        password: str,
        client: str,
    ) -> UserRecord:
        """Create a pending viewer account, or raise AuthError (409 or 429).

        The new account cannot log in until an admin sets it to active, so
        signing up never gives anyone access to data by itself.
        """
        wait = self._signup_limiter.retry_after(client)
        if wait:
            raise AuthError(
                429,
                "TOO_MANY_SIGNUPS",
                f"Too many sign-ups from here. Try again in {wait} seconds.",
                headers={"Retry-After": str(wait)},
            )
        self._signup_limiter.record_failure(client)  # counts every attempt

        if self._users.username_or_email_taken(username, email):
            raise AuthError(409, "ALREADY_REGISTERED", ALREADY_REGISTERED)
        user = self._users.create_pending_viewer(
            username, full_name, email, hash_password(password)
        )
        if user is None:
            raise AuthError(409, "ALREADY_REGISTERED", ALREADY_REGISTERED)
        # Never the password or its hash.
        logger.info("New account %s (user_id %s), pending", username, user.user_id)
        return user
