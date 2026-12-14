
"""store hashed session token instead of raw

Revision ID: 106a6957a2fd
Revises: 5e62849032d4
Create Date: 2026-12-14 13:08:52.352876
"""

from typing import Sequence, Union
import hashlib

from alembic import op
import sqlalchemy as sa


# revision identifiers
revision: str = "106a6957a2fd"
down_revision: Union[str, Sequence[str], None] = "5e62849032d4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Rename column and increase length to 64
    op.alter_column(
        "sessions",
        "session_id",
        new_column_name="session_token_hash",
        existing_type=sa.String(length=36),
        type_=sa.String(length=64),
        existing_nullable=False,
    )

    # 2. Hash existing raw session tokens
    conn = op.get_bind()

    rows = conn.execute(
        sa.text("SELECT id, session_token_hash FROM sessions")
    ).fetchall()

    for row_id, raw_token in rows:
        token_hash = hashlib.sha256(
            raw_token.encode("utf-8")
        ).hexdigest()

        conn.execute(
            sa.text(
                """
                UPDATE sessions
                SET session_token_hash = :token_hash
                WHERE id = :id
                """
            ),
            {
                "token_hash": token_hash,
                "id": row_id,
            },
        )

    # 3. Replace old index with unique constraint
    op.drop_index(
        "ix_sessions_session_id",
        table_name="sessions",
    )

    op.create_unique_constraint(
        "uq_sessions_session_token_hash",
        "sessions",
        ["session_token_hash"],
    )


def downgrade() -> None:
    # SHA-256 cannot be reversed.
    # Delete sessions before restoring the old schema.
    conn = op.get_bind()
    conn.execute(sa.text("DELETE FROM sessions"))

    # 1. Drop new unique constraint
    op.drop_constraint(
        "uq_sessions_session_token_hash",
        "sessions",
        type_="unique",
    )

    # 2. Restore original column
    op.alter_column(
        "sessions",
        "session_token_hash",
        new_column_name="session_id",
        existing_type=sa.String(length=64),
        type_=sa.String(length=36),
        existing_nullable=False,
    )

    # 3. Restore original unique index
    op.create_index(
        "ix_sessions_session_id",
        "sessions",
        ["session_id"],
        unique=True,
    )
