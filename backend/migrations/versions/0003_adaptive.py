"""Owner-scoped plan proposals."""

from alembic import op

revision = "0003_adaptive"
down_revision = "0002_core_permissions"


def upgrade() -> None:
    op.execute(
        "GRANT SELECT, INSERT, UPDATE(status, decided_at, updated_at) ON beyondcode.plan_revisions TO beyondcode_api"
    )


def downgrade() -> None:
    op.execute(
        "REVOKE SELECT, INSERT, UPDATE(status, decided_at, updated_at) ON beyondcode.plan_revisions FROM beyondcode_api"
    )
