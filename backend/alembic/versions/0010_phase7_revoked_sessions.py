"""Persist revoked bearer tokens so logout invalidates API sessions.

Revision ID: 0010_phase7_revoked_sessions
Revises: 0009_phase7_dataset_access_grants
"""

from collections.abc import Sequence

from alembic import op
from app import governance_models  # noqa: F401
from app.database.base import Base

revision: str = "0010_phase7_revoked_sessions"
down_revision: str | None = "0009_phase7_dataset_access_grants"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    Base.metadata.create_all(
        op.get_bind(),
        tables=[Base.metadata.tables["revoked_tokens"]],
    )


def downgrade() -> None:
    Base.metadata.drop_all(
        op.get_bind(),
        tables=[Base.metadata.tables["revoked_tokens"]],
    )
