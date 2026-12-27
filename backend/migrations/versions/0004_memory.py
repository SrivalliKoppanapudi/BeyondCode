"""Enable management of explicitly approved memories under existing owner RLS."""

from alembic import op

revision = "0004_memory"
down_revision = "0003_adaptive"


def upgrade() -> None:
    op.execute("GRANT INSERT, UPDATE, DELETE ON beyondcode.ai_memories TO beyondcode_api")


def downgrade() -> None:
    op.execute("REVOKE INSERT, UPDATE, DELETE ON beyondcode.ai_memories FROM beyondcode_api")
