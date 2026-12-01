"""Enforce case-insensitive uniqueness for user emails.

Revision ID: f4a1c2e7ab30
Revises: 2cb426680626
"""

import sqlalchemy as sa
from alembic import op


revision = "f4a1c2e7ab30"
down_revision = "2cb426680626"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True)
    op.drop_constraint("users_email_key", "users", type_="unique")


def downgrade() -> None:
    op.create_unique_constraint("users_email_key", "users", ["email"])
    op.drop_index("uq_users_email_lower", table_name="users")
