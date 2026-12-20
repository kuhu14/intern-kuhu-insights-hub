from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

# One engine (connection pool) for the whole process. Creating it does not connect;
# the first query does.
engine = create_engine(settings.database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine)

# Week 9: the SQL tool runs the model's queries through this one, logged in as
# readonly_app (migration 0007). It can only read v_sales_scoped, and Postgres
# cancels any statement after 5 s. Use it with app.db.scoped.scoped_connection.
readonly_engine = create_engine(
    settings.readonly_database_url, pool_pre_ping=True, pool_size=5, max_overflow=0
)
