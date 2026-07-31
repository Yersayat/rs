"""add shipment fields

Revision ID: 20260801_0002
Revises: 20260731_0001
Create Date: 2026-08-01
"""

from alembic import op
import sqlalchemy as sa

revision = "20260801_0002"
down_revision = "20260731_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("movement_operations", sa.Column("route", sa.String(length=80), nullable=True), schema="ops")
    op.add_column(
        "movement_operations",
        sa.Column("transport_type", sa.String(length=40), nullable=False, server_default="Rail"),
        schema="ops",
    )
    op.add_column(
        "movement_operations",
        sa.Column("registration_type", sa.String(length=40), nullable=False, server_default="Common"),
        schema="ops",
    )
    op.add_column("shipment_documents", sa.Column("net_mass", sa.Numeric(18, 3), nullable=True), schema="ops")
    op.add_column("shipment_documents", sa.Column("density_standard", sa.Numeric(18, 4), nullable=True), schema="ops")
    op.add_column("shipment_documents", sa.Column("density", sa.Numeric(18, 4), nullable=True), schema="ops")
    op.add_column("shipment_documents", sa.Column("temperature", sa.Numeric(18, 3), nullable=True), schema="ops")
    op.add_column("shipment_documents", sa.Column("volume", sa.Numeric(18, 3), nullable=True), schema="ops")
    op.add_column("shipment_documents", sa.Column("railcar_count", sa.Integer(), nullable=True), schema="ops")


def downgrade() -> None:
    op.drop_column("shipment_documents", "railcar_count", schema="ops")
    op.drop_column("shipment_documents", "volume", schema="ops")
    op.drop_column("shipment_documents", "temperature", schema="ops")
    op.drop_column("shipment_documents", "density", schema="ops")
    op.drop_column("shipment_documents", "density_standard", schema="ops")
    op.drop_column("shipment_documents", "net_mass", schema="ops")
    op.drop_column("movement_operations", "registration_type", schema="ops")
    op.drop_column("movement_operations", "transport_type", schema="ops")
    op.drop_column("movement_operations", "route", schema="ops")
