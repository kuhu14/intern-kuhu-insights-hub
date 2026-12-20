"""Shared test fixtures.

The Week 3 API tests use `client`. Which data source it reads comes from the
REPOSITORY setting, so the same tests run against either one:

    python -m pytest                           # REPOSITORY=file (the CSV, default)
    $env:REPOSITORY = "postgres"; python -m pytest

The Week 4 database tests use `db_conn` and are skipped if Postgres is not reachable.

Week 7: every data endpoint needs a login, and users live in Postgres, so the
tests need Postgres with the users seeded even in file mode. `client` is logged
in as admin01 (no scope, sees everything); `anon_client` sends no token.

Week 9: questions asked in tests are not written to the real chat_log table.
Every test gets `chat_log`, a list in memory, instead; tests/test_chat_log.py
asks for `real_chat_log` to use the table and deletes its rows afterwards.

Week 10: no test calls the real embedding model. Every test gets `doc_search`,
which finds the passages a test gives it (none by default) and records the
queries; see tests/test_chat_docs.py.
"""

import os
from collections.abc import Callable, Iterator

# Tests sign tokens with their own secret, never the real one in .env.
# Set before app.config is imported; a JWT_SECRET already in the environment wins.
os.environ.setdefault(
    "JWT_SECRET", "test-only-secret-not-used-anywhere-real-0123456789"
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Connection, Engine, text  # noqa: E402
from sqlalchemy.exc import OperationalError, ProgrammingError  # noqa: E402

from app.config import settings  # noqa: E402
from app.dependencies import get_chat_log_repository, get_doc_searcher  # noqa: E402
from app.main import app  # noqa: E402
from app.rag.search import DocHit  # noqa: E402
from app.repositories.chat_log_repository import ChatLogEntry  # noqa: E402
from app.security import create_access_token  # noqa: E402

EXPECTED_SALES_ROWS = 5418
SETUP_HINT = (
    "Start Postgres, then from backend/ run:\n"
    "  python -m alembic upgrade head\n"
    "  python scripts/seed_db.py\n"
    "  python scripts/seed_users.py"
)


def _database_engine() -> Engine | None:
    """Return the app's engine if Postgres answers, otherwise None."""
    from app.db.session import engine

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError:
        return None
    return engine


def _require_seeded_database() -> None:
    """Stop the run with a clear message if Postgres mode cannot work."""
    engine = _database_engine()
    if engine is None:
        pytest.exit(f"REPOSITORY=postgres but Postgres is not reachable.\n{SETUP_HINT}")
    try:
        with engine.connect() as conn:
            rows = conn.scalar(text("SELECT COUNT(*) FROM v_sales_denorm"))
    except ProgrammingError:
        pytest.exit(f"The view v_sales_denorm does not exist.\n{SETUP_HINT}")
    if rows != EXPECTED_SALES_ROWS:
        pytest.exit(
            f"Expected {EXPECTED_SALES_ROWS} sales in Postgres, found {rows}.\n"
            f"{SETUP_HINT}"
        )


def _require_seeded_users() -> dict[str, int]:
    """Return username -> user_id, or stop the run if there are no users.

    Stops too if migration 0005 (users.token_version) has not been run.
    """
    engine = _database_engine()
    if engine is None:
        pytest.exit(f"Logins need Postgres, which is not reachable.\n{SETUP_HINT}")
    try:
        with engine.connect() as conn:
            rows = conn.execute(text("SELECT username, user_id FROM users")).all()
            conn.execute(text("SELECT token_version FROM users LIMIT 1"))
    except ProgrammingError:
        pytest.exit(
            f"The users table or users.token_version does not exist.\n{SETUP_HINT}"
        )
    if not rows:
        pytest.exit(f"No users in Postgres.\n{SETUP_HINT}")
    return dict(rows)


@pytest.fixture(scope="session")
def auth_headers() -> Callable[[str], dict[str, str]]:
    """auth_headers("rm_north") -> an Authorization header for that user.

    Makes the token directly (no password needed), signed with the test secret.
    It carries the user's token_version as it is now, so call it again after a
    test changes the user: by then the old header is logged out.
    """
    _require_seeded_users()
    from app.db.session import engine

    def headers_for(username: str) -> dict[str, str]:
        with engine.connect() as conn:
            user_id, version = conn.execute(
                text("SELECT user_id, token_version FROM users WHERE username = :u"),
                {"u": username},
            ).one()
        token = create_access_token(user_id, version)
        return {"Authorization": f"Bearer {token}"}

    return headers_for


@pytest.fixture(scope="session")
def client(auth_headers) -> Iterator[TestClient]:
    """One client for the whole run, logged in as admin01, who sees all data.

    `with` runs startup so the data loads. A request can still send its own
    Authorization header to act as someone else.
    """
    if settings.repository == "postgres":
        _require_seeded_database()
    with TestClient(app, headers=auth_headers("admin01")) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def anon_client() -> Iterator[TestClient]:
    """A client that sends no token, to check that routes refuse it."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def db_engine() -> Engine:
    engine = _database_engine()
    if engine is None:
        pytest.skip(f"Postgres is not reachable.\n{SETUP_HINT}")
    return engine


@pytest.fixture(scope="session")
def readonly_db_engine() -> Engine:
    """The engine the Week 9 SQL tool uses, logged in as readonly_app."""
    from app.db.session import readonly_engine

    if not settings.readonly_app_password:
        pytest.skip(
            "READONLY_APP_PASSWORD is not set in .env. Set it, then from backend/ run:\n"
            "  python -m alembic upgrade head\n"
            "  python scripts/set_readonly_password.py"
        )
    try:
        with readonly_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError as error:
        pytest.fail(
            "Cannot log in as readonly_app. Run 'python -m alembic upgrade head' "
            f"and 'python scripts/set_readonly_password.py'.\n{error}"
        )
    return readonly_engine


@pytest.fixture
def db_conn(db_engine: Engine) -> Iterator[Connection]:
    """A connection inside a transaction that is always rolled back.

    Tests can insert rows freely; nothing they do is saved to the database.
    """
    with db_engine.connect() as conn:
        transaction = conn.begin()
        try:
            yield conn
        finally:
            transaction.rollback()


class MemoryChatLog:
    """Stands in for ChatLogRepository: keeps the rows in a list."""

    def __init__(self) -> None:
        self.entries: list[ChatLogEntry] = []
        self.feedback: dict[int, int] = {}

    def add(self, entry: ChatLogEntry) -> int:
        self.entries.append(entry)
        return len(self.entries)  # chat_id 1, 2, ...

    def set_feedback(self, chat_id: int, user_id: int, feedback: int) -> bool:
        if not 1 <= chat_id <= len(self.entries):
            return False
        if self.entries[chat_id - 1].user_id != user_id:
            return False
        self.feedback[chat_id] = feedback
        return True


@pytest.fixture(autouse=True)
def chat_log() -> Iterator[MemoryChatLog]:
    """Every test: questions go to a list, never to the real chat_log table."""
    memory = MemoryChatLog()
    app.dependency_overrides[get_chat_log_repository] = lambda: memory
    yield memory
    app.dependency_overrides.pop(get_chat_log_repository, None)


class FakeDocSearch:
    """Stands in for search_docs in the chat: returns `hits`, or raises `error`."""

    def __init__(self) -> None:
        self.hits: list[DocHit] = []
        self.error: Exception | None = None
        self.queries: list[str] = []

    def __call__(self, query: str) -> list[DocHit]:
        self.queries.append(query)
        if self.error is not None:
            raise self.error
        return list(self.hits)


@pytest.fixture(autouse=True)
def doc_search() -> Iterator[FakeDocSearch]:
    """Every test: the chat's search_docs never reaches Ollama or doc_chunks."""
    fake = FakeDocSearch()
    app.dependency_overrides[get_doc_searcher] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_doc_searcher, None)
