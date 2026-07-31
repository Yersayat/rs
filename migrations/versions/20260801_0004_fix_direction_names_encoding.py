"""fix direction names encoding

Revision ID: 20260801_0004
Revises: 20260801_0003
Create Date: 2026-08-01
"""

from alembic import op

revision = "20260801_0004"
down_revision = "20260801_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE ops.operation_directions
        SET name = N'Эстакада Гудрон - вход',
            destination_name = N'Эстакада Гудрон'
        WHERE id = '11111111-1111-1111-1111-111111111111';

        UPDATE ops.operation_directions
        SET name = N'Эстакада Мазут - вход',
            destination_name = N'Эстакада Мазут'
        WHERE id = '22222222-2222-2222-2222-222222222222';

        UPDATE ops.operation_directions
        SET name = N'ТТУ Гудрон - вход',
            destination_name = N'ТТУ Гудрон'
        WHERE id = '33333333-3333-3333-3333-333333333333';
        """
    )


def downgrade() -> None:
    pass
