"""Оборудование переговорок."""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"


def upgrade():
    op.create_table(
        "equipment",
        sa.Column("resource_id", sa.BigInteger(), sa.ForeignKey("resources.id", ondelete="CASCADE"),
                  primary_key=True),
        sa.Column("kind", sa.String(16), primary_key=True),
        sa.CheckConstraint("kind IN ('projector', 'board', 'video')", name="valid_equipment_kind"),
    )
    op.create_index("ix_equipment_kind_room", "equipment", ["kind", "resource_id"])


def downgrade():
    op.drop_table("equipment")
