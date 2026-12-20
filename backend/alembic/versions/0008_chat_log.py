"""chat_log: one row per question asked in the chat, with the user's thumbs up/down

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-16

Week 9, Task 9. Each answered question is recorded: who asked (user_id), the
question, the reply, the last SQL that ran and how many rows it gave, how long
the answer took (duration_ms), how many model and tool calls it needed, and how
it ended (status). The user can then rate the answer: feedback is 1 (thumbs up),
-1 (thumbs down) or NULL (not rated).

- status: ok (answered), guardrail (a fixed reply, no model call) or error
  (the model could not be reached).
- guard_kind: which guardrail answered, e.g. write_request; NULL otherwise.
- readonly_app (migration 0007) gets no grant here, so the SQL the model writes
  can never read the questions other users asked.
- Deleting a user is refused while they have chat_log rows (the foreign key):
  users are disabled, never deleted.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "chat_log",
        sa.Column("chat_id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "asked_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("sql_text", sa.Text(), nullable=True),
        sa.Column("row_count", sa.Integer(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("llm_calls", sa.Integer(), nullable=False),
        sa.Column("tool_calls", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("guard_kind", sa.String(length=30), nullable=True),
        sa.Column("feedback", sa.SmallInteger(), nullable=True),
        sa.Column("feedback_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('ok', 'guardrail', 'error')",
            name=op.f("ck_chat_log_status_valid"),
        ),
        sa.CheckConstraint(
            "feedback IN (-1, 1)", name=op.f("ck_chat_log_feedback_valid")
        ),
        sa.CheckConstraint(
            "duration_ms >= 0", name=op.f("ck_chat_log_duration_not_negative")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.user_id"], name=op.f("fk_chat_log_user_id_users")
        ),
        sa.PrimaryKeyConstraint("chat_id", name=op.f("pk_chat_log")),
    )
    # "My last questions" and "this user's thumbs down" both start from the user.
    op.create_index(
        op.f("ix_chat_log_user_id_asked_at"), "chat_log", ["user_id", "asked_at"]
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_chat_log_user_id_asked_at"), table_name="chat_log")
    op.drop_table("chat_log")
