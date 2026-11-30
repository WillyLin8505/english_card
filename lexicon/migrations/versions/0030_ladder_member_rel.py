"""ladder_members.rel: synonym (difficulty bar) or related (narrower / broader, shown apart, never swapped in) (card #1555)."""
from alembic import op
import sqlalchemy as sa

revision = '0030'
down_revision = '0029'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('ladder_members', sa.Column('rel', sa.String(16), nullable=False, server_default='synonym'))


def downgrade():
    op.drop_column('ladder_members', 'rel')
