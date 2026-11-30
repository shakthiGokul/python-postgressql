"""auth owns customer_id, customers becomes profile

Flips the relationship: the auth table (account) now generates customer_id at signup,
and customers (profile) links to it. account_status moves from customers to auth.

Both tables were empty in every environment when this was written, so they are
rebuilt rather than altered column by column. Do NOT reuse this pattern on tables
that hold data.

Revision ID: 5c0262001a4e
Revises: c84017b85ec1
Create Date: 2026-11-30 10:39:12.428652

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5c0262001a4e"
down_revision: Union[str, Sequence[str], None] = "c84017b85ec1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _status_column() -> sa.Column:
    return sa.Column(
        "account_status",
        sa.Enum(
            "active", "inactive", "disabled",
            name="ck_auth_account_status", native_enum=False, create_constraint=True, length=20,
        ),
        server_default="active",
        nullable=False,
    )


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    ]


def _guard_empty() -> None:
    # Refuse to run if either table has rows, instead of silently deleting data
    bind = op.get_bind()
    for table in ("auth", "customers"):
        if bind.execute(sa.text(f"select exists (select 1 from {table})")).scalar():
            raise RuntimeError(f"{table} has rows; this migration only supports empty tables")


def upgrade() -> None:
    """Upgrade schema."""
    _guard_empty()
    op.drop_table("auth")  # drop first: it references customers
    op.drop_table("customers")

    # Account: generates customer_id
    op.create_table(
        "auth",
        sa.Column("customer_id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("user_name", sa.String(length=100), nullable=False),
        sa.Column("password", sa.String(length=255), nullable=False),
        _status_column(),
        *_timestamps(),
        sa.PrimaryKeyConstraint("customer_id"),
    )
    op.create_index(op.f("ix_auth_user_name"), "auth", ["user_name"], unique=True)

    # Profile: customer_id is the owning account's ID
    op.create_table(
        "customers",
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=100), nullable=False),
        sa.Column("email_id", sa.String(length=255), nullable=False),
        sa.Column("mobile_number", sa.String(length=20), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(["customer_id"], ["auth.customer_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("customer_id"),
    )
    op.create_index(op.f("ix_customers_email_id"), "customers", ["email_id"], unique=True)
    op.create_index(op.f("ix_customers_mobile_number"), "customers", ["mobile_number"], unique=True)
    op.create_index(op.f("ix_customers_first_name"), "customers", ["first_name"], unique=False)
    op.create_index(op.f("ix_customers_last_name"), "customers", ["last_name"], unique=False)


def downgrade() -> None:
    """Downgrade schema: back to customers owning customer_id (revision c84017b85ec1)."""
    _guard_empty()
    op.drop_table("customers")  # drop first: it references auth
    op.drop_table("auth")

    op.create_table(
        "customers",
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=100), nullable=False),
        sa.Column("email_id", sa.String(length=255), nullable=False),
        sa.Column("mobile_number", sa.String(length=20), nullable=True),
        _status_column(),
        *_timestamps(),
        sa.PrimaryKeyConstraint("customer_id"),
    )
    op.create_index(op.f("ix_customers_email_id"), "customers", ["email_id"], unique=True)
    op.create_index(op.f("ix_customers_mobile_number"), "customers", ["mobile_number"], unique=True)
    op.create_index(op.f("ix_customers_first_name"), "customers", ["first_name"], unique=False)
    op.create_index(op.f("ix_customers_last_name"), "customers", ["last_name"], unique=False)
    op.create_index(op.f("ix_customers_account_status"), "customers", ["account_status"], unique=False)

    op.create_table(
        "auth",
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("user_name", sa.String(length=100), nullable=False),
        sa.Column("password", sa.String(length=255), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.customer_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("customer_id"),
    )
    op.create_index(op.f("ix_auth_user_name"), "auth", ["user_name"], unique=True)
