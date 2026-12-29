"""SQLAlchemy models for the Week 4 Postgres schema (see docs/erd.md).

A column typed Mapped[X] is NOT NULL; Mapped[X | None] would allow NULL.
Money uses Numeric (exact decimals), never Float.
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Region(Base):
    __tablename__ = "regions"

    region_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    region_name: Mapped[str] = mapped_column(String(50), unique=True)

    states: Mapped[list["State"]] = relationship(back_populates="region")


class State(Base):
    __tablename__ = "states"

    state_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    state_name: Mapped[str] = mapped_column(String(50), unique=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.region_id"))

    region: Mapped[Region] = relationship(back_populates="states")
    distributors: Mapped[list["Distributor"]] = relationship(back_populates="state")


class Distributor(Base):
    __tablename__ = "distributors"

    # The number in the code: D007 -> 7.
    distributor_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    distributor_code: Mapped[str] = mapped_column(String(10), unique=True)
    distributor_name: Mapped[str] = mapped_column(String(100))
    state_id: Mapped[int] = mapped_column(ForeignKey("states.state_id"))
    city: Mapped[str] = mapped_column(String(50))

    state: Mapped[State] = relationship(back_populates="distributors")
    sales: Mapped[list["Sale"]] = relationship(back_populates="distributor")


class Brand(Base):
    __tablename__ = "brands"

    brand_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    brand_name: Mapped[str] = mapped_column(String(50), unique=True)

    skus: Mapped[list["Sku"]] = relationship(back_populates="brand")


class Sku(Base):
    __tablename__ = "skus"

    sku_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    sku_code: Mapped[str] = mapped_column(String(20), unique=True)
    sku_name: Mapped[str] = mapped_column(String(100))
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.brand_id"))
    category: Mapped[str] = mapped_column(String(50))
    pack_size: Mapped[str] = mapped_column(String(20))
    mrp: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    brand: Mapped[Brand] = relationship(back_populates="skus")
    sales: Mapped[list["Sale"]] = relationship(back_populates="sku")


class Sale(Base):
    __tablename__ = "sales"
    __table_args__ = (
        # Returns must have a negative quantity, normal sales a positive one.
        CheckConstraint(
            "(is_return AND quantity < 0) OR (NOT is_return AND quantity > 0)",
            name="return_quantity_sign",
        ),
    )

    sale_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    invoice_no: Mapped[str] = mapped_column(String(30), unique=True)
    # index=True: indexes added in migration 0002_add_indexes.
    invoice_date: Mapped[date] = mapped_column(index=True)
    distributor_id: Mapped[int] = mapped_column(
        ForeignKey("distributors.distributor_id"), index=True
    )
    sku_id: Mapped[int] = mapped_column(ForeignKey("skus.sku_id"), index=True)
    channel: Mapped[str] = mapped_column(String(20))
    quantity: Mapped[int]
    net_value: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    is_return: Mapped[bool]

    distributor: Mapped[Distributor] = relationship(back_populates="sales")
    sku: Mapped[Sku] = relationship(back_populates="sales")


class RolePermission(Base):
    """One row per role, one TRUE/FALSE column per permission (migration 0004)."""

    __tablename__ = "role_permissions"

    role: Mapped[str] = mapped_column(String(30), primary_key=True)
    view_dashboard: Mapped[bool]
    view_sales: Mapped[bool]
    export_data: Mapped[bool]
    use_ai_chat: Mapped[bool]
    manage_users: Mapped[bool]
    description: Mapped[str] = mapped_column(String(200))

    users: Mapped[list["User"]] = relationship(back_populates="permissions")


class User(Base):
    """A person who can log in (migration 0004). Only the password hash is stored."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'disabled', 'pending')", name="status_valid"
        ),
    )

    # Seeded users keep the id from the users sheet (rm_north = 3); accounts
    # made on /register get the next one from users_user_id_seq (migration 0010).
    user_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=False,
        server_default=text("nextval('users_user_id_seq')"),
    )
    username: Mapped[str] = mapped_column(String(50), unique=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    role: Mapped[str] = mapped_column(ForeignKey("role_permissions.role"))
    # NULL = sees every region / brand. Otherwise it must name a real one.
    region_scope: Mapped[str | None] = mapped_column(ForeignKey("regions.region_name"))
    brand_scope: Mapped[str | None] = mapped_column(ForeignKey("brands.brand_name"))
    # active, disabled, or pending: registered on /register, waiting for an admin.
    status: Mapped[str] = mapped_column(String(10), server_default="active")
    password_hash: Mapped[str] = mapped_column(String(255))
    # Raised by a database trigger whenever the user or their role changes
    # (migration 0005); tokens with an older version are refused.
    token_version: Mapped[int] = mapped_column(server_default="1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    permissions: Mapped[RolePermission] = relationship(back_populates="users")


class ChatLog(Base):
    """One question asked in the chat and how it was answered (migration 0008).

    feedback is the user's rating: 1 thumbs up, -1 thumbs down, NULL not rated.
    """

    __tablename__ = "chat_log"
    __table_args__ = (
        CheckConstraint("status IN ('ok', 'guardrail', 'error')", name="status_valid"),
        CheckConstraint("feedback IN (-1, 1)", name="feedback_valid"),
        CheckConstraint("duration_ms >= 0", name="duration_not_negative"),
        Index("ix_chat_log_user_id_asked_at", "user_id", "asked_at"),
    )

    chat_id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    asked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    # The last query that ran for this answer; NULL if none ran.
    sql_text: Mapped[str | None] = mapped_column(Text)
    row_count: Mapped[int | None]
    duration_ms: Mapped[int]  # from the question to the end of the answer
    llm_calls: Mapped[int]
    tool_calls: Mapped[int]
    status: Mapped[str] = mapped_column(String(10))
    guard_kind: Mapped[str | None] = mapped_column(String(30))
    feedback: Mapped[int | None] = mapped_column(SmallInteger)
    feedback_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
