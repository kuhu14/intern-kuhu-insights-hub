"""Give the readonly_app role (migration 0007) the password from .env.

    python scripts/set_readonly_password.py

Reads READONLY_APP_PASSWORD from .env and runs ALTER ROLE as the app's own
user. Run it once after "alembic upgrade head", and again whenever you change
the password in .env.

The password is turned into a SCRAM-SHA-256 hash on this computer first, so the
plain password is never sent to Postgres, written to its logs, or printed.
"""

import sys
from pathlib import Path

# Lets "python scripts/set_readonly_password.py" find the app package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from psycopg import sql  # noqa: E402

from app.config import settings  # noqa: E402
from app.db.session import engine  # noqa: E402

MIN_LENGTH = 16


def main() -> int:
    role = settings.readonly_app_user
    password = settings.readonly_app_password
    if len(password) < MIN_LENGTH:
        print(
            f"Set READONLY_APP_PASSWORD in .env (at least {MIN_LENGTH} characters).\n"
            'Make one with: python -c "import secrets; '
            'print(secrets.token_urlsafe(24))"'
        )
        return 1

    raw = engine.raw_connection()
    try:
        conn = raw.driver_connection  # the psycopg connection
        hashed = conn.pgconn.encrypt_password(
            password.encode(), role.encode(), b"scram-sha-256"
        )
        conn.execute(
            sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                sql.Identifier(role), sql.Literal(hashed.decode())
            )
        )
        conn.commit()
    finally:
        raw.close()
    print(f"Password set for the {role} role.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
