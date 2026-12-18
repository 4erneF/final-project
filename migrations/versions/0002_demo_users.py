"""Учебные пользователи для приёмочных тестов."""
from alembic import op
from argon2 import PasswordHasher
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"


def upgrade():
    hasher = PasswordHasher()
    for name in ("alice", "bob", "admin"):
        op.get_bind().execute(
            sa.text("""
                INSERT INTO users (username, password_hash, is_admin)
                VALUES (:name, :password_hash, :is_admin)
            """),
            {
                "name": name,
                "password_hash": hasher.hash(f"{name}-secret"),
                "is_admin": name == "admin",
            },
        )


def downgrade():
    op.execute("DELETE FROM users WHERE username IN ('alice', 'bob', 'admin')")
