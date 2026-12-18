"""create booking tables

Revision ID: 0001
Revises:
Create Date: 2026-12-18 15:03:09.244777

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('resources',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('capacity', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint('capacity BETWEEN 1 AND 500', name='valid_capacity'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_resources_active_id', 'resources', ['is_active', 'id'], unique=False)
    op.create_table('users',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('username', sa.String(length=64), nullable=False),
        sa.Column('password_hash', sa.String(), nullable=False),
        sa.Column('is_admin', sa.Boolean(), server_default='false', nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('username')
    )
    op.create_table('booking_requests',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('key', sa.Uuid(), nullable=False),
        sa.Column('request_hash', sa.String(length=64), nullable=False),
        sa.Column('response', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('user_id', 'key')
    )
    op.create_table('bookings',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('resource_id', sa.BigInteger(), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ends_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(length=16), server_default='pending', nullable=False),
        sa.Column('comment', sa.String(length=500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('calendar_data_stale', sa.Boolean(), server_default='false', nullable=False),
        sa.CheckConstraint("ends_at - starts_at BETWEEN interval '15 minutes' AND interval '8 hours'", name='valid_duration'),
        sa.CheckConstraint("status IN ('pending', 'confirmed', 'cancelled')", name='valid_status'),
        sa.ForeignKeyConstraint(['resource_id'], ['resources.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_bookings_pending', 'bookings', ['created_at'], unique=False, postgresql_where=sa.text("status = 'pending'"))
    op.create_index('ix_bookings_room_start', 'bookings', ['resource_id', 'starts_at'], unique=False)
    op.create_index('ix_bookings_user_created', 'bookings', ['user_id', 'created_at', 'id'], unique=False)
    op.create_index('ix_bookings_user_start', 'bookings', ['user_id', 'starts_at', 'id'], unique=False)
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute("""
        ALTER TABLE bookings ADD CONSTRAINT bookings_no_overlap
        EXCLUDE USING gist (
            resource_id WITH =,
            tstzrange(starts_at, ends_at, '[)') WITH &&
        ) WHERE (status IN ('pending', 'confirmed'))
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_bookings_user_start', table_name='bookings')
    op.drop_index('ix_bookings_user_created', table_name='bookings')
    op.drop_index('ix_bookings_room_start', table_name='bookings')
    op.drop_index('ix_bookings_pending', table_name='bookings', postgresql_where=sa.text("status = 'pending'"))
    op.drop_table('bookings')
    op.drop_table('booking_requests')
    op.drop_table('users')
    op.drop_index('ix_resources_active_id', table_name='resources')
    op.drop_table('resources')
