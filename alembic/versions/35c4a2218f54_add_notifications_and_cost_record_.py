"""add notifications and cost record invoice link

Revision ID: 35c4a2218f54
Revises: b2e412d39c1c
Create Date: 2026-12-08 00:00:23.246697
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "35c4a2218f54"
down_revision: str | None = "b2e412d39c1c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "notifications",
        sa.Column("member_id", sa.String(length=36), nullable=True),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("level", sa.String(length=16), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("source_type", sa.String(length=64), nullable=True),
        sa.Column("source_id", sa.String(length=36), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivery_status", sa.String(length=16), nullable=False),
        sa.Column("delivered_channels", sa.JSON(), nullable=True),
        sa.Column("delivery_error", sa.Text(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["member_id"], ["members.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_notifications_org_member",
        "notifications",
        ["organization_id", "member_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notifications_organization_id"),
        "notifications",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        "ix_notifications_unread",
        "notifications",
        ["organization_id", "is_read"],
        unique=False,
    )
    op.add_column(
        "cost_records", sa.Column("invoice_id", sa.String(length=36), nullable=True)
    )
    op.create_index(
        op.f("ix_cost_records_invoice_id"), "cost_records", ["invoice_id"], unique=False
    )
    # SQLite 不支持直接 ALTER ADD CONSTRAINT，用 batch 模式重建表
    with op.batch_alter_table("cost_records") as batch_op:
        batch_op.create_foreign_key(
            "fk_cost_records_invoice_id", "invoices", ["invoice_id"], ["id"]
        )


def downgrade() -> None:
    with op.batch_alter_table("cost_records") as batch_op:
        batch_op.drop_constraint("fk_cost_records_invoice_id", type_="foreignkey")
    op.drop_index(op.f("ix_cost_records_invoice_id"), table_name="cost_records")
    op.drop_column("cost_records", "invoice_id")
    op.drop_index("ix_notifications_unread", table_name="notifications")
    op.drop_index(op.f("ix_notifications_organization_id"), table_name="notifications")
    op.drop_index("ix_notifications_org_member", table_name="notifications")
    op.drop_table("notifications")
