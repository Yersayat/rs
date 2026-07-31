"""create ops tables

Revision ID: 20260731_0001
Revises:
Create Date: 2026-07-31
"""

from alembic import op
import sqlalchemy as sa

revision = "20260731_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("IF SCHEMA_ID('ops') IS NULL EXEC('CREATE SCHEMA ops')")

    op.create_table(
        "movement_operations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("legacy_transfer_id", sa.String(length=36), nullable=True),
        sa.Column("shift_date", sa.Date(), nullable=False),
        sa.Column("source_name", sa.String(length=120), nullable=False),
        sa.Column("destination_name", sa.String(length=120), nullable=False),
        sa.Column("product_name", sa.String(length=120), nullable=True),
        sa.Column("start_time", sa.DateTime(), nullable=False),
        sa.Column("end_time", sa.DateTime(), nullable=True),
        sa.Column("mass_source", sa.Numeric(18, 3), nullable=True),
        sa.Column("mass_destination", sa.Numeric(18, 3), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("created_by", sa.String(length=120), nullable=True),
        sa.Column("closed_by", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        schema="ops",
    )
    op.create_index(
        "ix_ops_movement_shift_status",
        "movement_operations",
        ["shift_date", "status"],
        schema="ops",
    )

    op.create_table(
        "shipment_documents",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("operation_id", sa.String(length=36), nullable=False),
        sa.Column("gross_mass", sa.Numeric(18, 3), nullable=False),
        sa.Column("documents_ready_time", sa.DateTime(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("created_by", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["operation_id"],
            ["ops.movement_operations.id"],
            name="fk_shipment_documents_operation",
        ),
        schema="ops",
    )
    op.create_index(
        "ix_ops_shipment_operation",
        "shipment_documents",
        ["operation_id"],
        unique=True,
        schema="ops",
    )

    op.create_table(
        "audit_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.String(length=36), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("operator_name", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        schema="ops",
    )
    op.create_index(
        "ix_ops_audit_entity",
        "audit_events",
        ["entity_type", "entity_id"],
        schema="ops",
    )


def downgrade() -> None:
    op.drop_index("ix_ops_audit_entity", table_name="audit_events", schema="ops")
    op.drop_table("audit_events", schema="ops")
    op.drop_index("ix_ops_shipment_operation", table_name="shipment_documents", schema="ops")
    op.drop_table("shipment_documents", schema="ops")
    op.drop_index("ix_ops_movement_shift_status", table_name="movement_operations", schema="ops")
    op.drop_table("movement_operations", schema="ops")
