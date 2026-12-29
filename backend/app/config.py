from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

# config.py -> app/ -> backend/ -> repo root
REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="INSIGHTS_",
        env_file=REPO_ROOT / ".env",  # read if present; a missing file is fine
        extra="ignore",  # .env may hold variables this class does not use
    )

    app_name: str = "Insights Hub Sales API"
    sales_csv_path: Path = REPO_ROOT / "data_pipeline" / "output" / "clean_sales.csv"
    # Only the local frontend may call this API from a browser.
    cors_origins: list[str] = ["http://localhost:3000"]

    # Where sales data comes from: "file" (the Week 2 CSV) or "postgres".
    repository: Literal["file", "postgres"] = Field(
        "file", validation_alias="REPOSITORY"
    )

    # Postgres connection: the same POSTGRES_* names that docker-compose.yml uses.
    postgres_user: str = Field("insights", validation_alias="POSTGRES_USER")
    postgres_password: str = Field("", validation_alias="POSTGRES_PASSWORD")
    postgres_db: str = Field("insights_hub", validation_alias="POSTGRES_DB")
    postgres_host: str = Field("localhost", validation_alias="POSTGRES_HOST")
    postgres_port: int = Field(5432, validation_alias="POSTGRES_PORT")

    # The login the Week 9 SQL tool uses (migration 0007): SELECT on
    # v_sales_scoped only, 5 s statement timeout. Set its password in .env, then
    # run scripts/set_readonly_password.py.
    readonly_app_user: str = Field("readonly_app", validation_alias="READONLY_APP_USER")
    readonly_app_password: str = Field("", validation_alias="READONLY_APP_PASSWORD")

    # Login tokens (Week 7). The secret signs every JWT, so it lives only in .env;
    # there is no default, and the app will not start without a long one.
    jwt_secret: str = Field(min_length=32, validation_alias="JWT_SECRET")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    # After this many wrong passwords for one username within the window, the
    # next attempts get 429 until the oldest failure is older than the window.
    login_max_failures: int = 5
    login_window_seconds: int = 60
    # Self-registration (/register): at most this many new accounts per window
    # from one client address, to stop scripts filling the users table.
    register_max_per_window: int = 5
    register_window_seconds: int = 3600

    # Local LLM through Ollama (Week 8). Change the model here or in .env only:
    # the rest of the app talks to app/llm/client.py, never to Ollama directly.
    ollama_url: str = Field("http://localhost:11434", validation_alias="OLLAMA_URL")
    llm_model_label: str = Field("llama3.1:8b", validation_alias="LLM_MODEL_LABEL")
    llm_model_chat: str = Field("llama3.1:8b", validation_alias="LLM_MODEL_CHAT")
    # Longest wait for the next piece of a reply. The first call after Ollama
    # starts also loads the model into memory, which can take a while on a laptop.
    llm_timeout_seconds: float = Field(
        120.0, gt=0, validation_alias="LLM_TIMEOUT_SECONDS"
    )
    llm_connect_timeout_seconds: float = Field(
        5.0, gt=0, validation_alias="LLM_CONNECT_TIMEOUT_SECONDS"
    )
    # How long Ollama keeps the model in memory after a call (about 5.5 GB for
    # llama3.1:8b). Loading it again makes the next question wait.
    llm_keep_alive: str = Field("30m", validation_alias="LLM_KEEP_ALIVE")
    # Extra tries after a failed call (so 2 means up to 3 calls), waiting
    # backoff, then 2x backoff, ... seconds between them.
    llm_max_retries: int = Field(2, ge=0, validation_alias="LLM_MAX_RETRIES")
    llm_retry_backoff_seconds: float = Field(
        1.0, ge=0, validation_alias="LLM_RETRY_BACKOFF_SECONDS"
    )

    # Documents for questions about policies and products (Week 10). The
    # embedding model runs in Ollama too; it must give 384 numbers per text,
    # the size of doc_chunks.embedding (see app/rag/embeddings.py).
    embed_model: str = Field(
        "snowflake-arctic-embed:33m", validation_alias="EMBED_MODEL"
    )
    docs_dir: Path = Field(
        REPO_ROOT / "datasets" / "week10" / "week10_documents",
        validation_alias="DOCS_DIR",
    )
    # How many passages the chat's search_docs gets (Task 8 tries 2, 4 and 8).
    rag_top_k: int = Field(4, ge=1, le=10, validation_alias="RAG_TOP_K")

    @property
    def database_url(self) -> URL:
        # URL.create safely escapes special characters such as "@" in the password.
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )

    @property
    def readonly_database_url(self) -> URL:
        """Same database, but logged in as readonly_app."""
        return self.database_url.set(
            username=self.readonly_app_user, password=self.readonly_app_password
        )


settings = Settings()
