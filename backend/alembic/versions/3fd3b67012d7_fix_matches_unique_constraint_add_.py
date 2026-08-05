"""fix_matches_unique_constraint_add_product_id

Revision ID: 3fd3b67012d7
Revises: 99ee1c87f423
Create Date: 2026-08-04 20:04:36.498573+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3fd3b67012d7'
down_revision: Union[str, None] = '99ee1c87f423'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("uq_match_user_channel_message", "matches", type_="unique")
    op.create_unique_constraint(
        "uq_match_user_product_channel_message",
        "matches",
        ["user_id", "product_id", "channel_id", "telegram_message_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_match_user_product_channel_message", "matches", type_="unique")
    op.create_unique_constraint(
        "uq_match_user_channel_message",
        "matches",
        ["user_id", "channel_id", "telegram_message_id"],
    )
