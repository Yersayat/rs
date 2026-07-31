"""create direction ref

Revision ID: 20260801_0003
Revises: 20260801_0002
Create Date: 2026-08-01
"""

from alembic import op
import sqlalchemy as sa

revision = "20260801_0003"
down_revision = "20260801_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "operation_directions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("transport_type", sa.String(length=40), nullable=False, server_default="Rail"),
        sa.Column("destination_name", sa.String(length=120), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("name", name="uq_ops_operation_directions_name"),
        schema="ops",
    )
    op.execute(
        """
        INSERT INTO ops.operation_directions (id, name, transport_type, destination_name, is_active, created_at)
        VALUES
        ('11111111-1111-1111-1111-111111111111', N'Эстакада Гудрон - вход', 'Rail', N'Эстакада Гудрон', 1, GETDATE()),
        ('22222222-2222-2222-2222-222222222222', N'Эстакада Мазут - вход', 'Rail', N'Эстакада Мазут', 1, GETDATE()),
        ('33333333-3333-3333-3333-333333333333', N'ТТУ Гудрон - вход', 'Rail', N'ТТУ Гудрон', 1, GETDATE())
        """
    )


def downgrade() -> None:
    op.drop_table("operation_directions", schema="ops")
