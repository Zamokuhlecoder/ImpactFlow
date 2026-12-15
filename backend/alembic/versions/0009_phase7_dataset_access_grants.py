"""Add dataset-scoped governance access grants.

Revision ID: 0009_phase7_dataset_access_grants
Revises: 0008_phase7_governance
"""

from collections.abc import Sequence

from alembic import op
from app import governance_models  # noqa: F401
from app.database.base import Base

revision: str = "0009_phase7_dataset_access_grants"
down_revision: str | None = "0008_phase7_governance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    Base.metadata.create_all(
        op.get_bind(),
        tables=[Base.metadata.tables["dataset_access_grants"]],
    )


def downgrade() -> None:
    Base.metadata.drop_all(
        op.get_bind(),
        tables=[Base.metadata.tables["dataset_access_grants"]],
    )
