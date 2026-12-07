"""Add tests and test questions

Revision ID: 15dbfd165330
Revises: 401b9cd86089
Create Date: 2026-12-05 23:30:27.544620

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel  # noqa: F401  (autogenerate emits sqlmodel.sql.sqltypes.AutoString)


# revision identifiers, used by Alembic.
revision: str = '15dbfd165330'
down_revision: Union[str, Sequence[str], None] = '401b9cd86089'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('tests',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('owner_id', sa.Uuid(), nullable=False),
    sa.Column('title', sqlmodel.sql.sqltypes.AutoString(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('difficulty', sqlmodel.sql.sqltypes.AutoString(length=8), nullable=False),
    sa.Column('duration_minutes', sa.Integer(), nullable=True),
    sa.Column('visibility', sqlmodel.sql.sqltypes.AutoString(length=8), nullable=False),
    sa.Column('group_id', sa.Uuid(), nullable=True),
    sa.Column('is_published', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name=op.f('ck_tests_difficulty')),
    sa.CheckConstraint("visibility <> 'group' OR group_id IS NOT NULL", name=op.f('ck_tests_group_required')),
    sa.CheckConstraint("visibility IN ('private', 'group', 'public')", name=op.f('ck_tests_visibility')),
    sa.CheckConstraint('duration_minutes IS NULL OR duration_minutes BETWEEN 1 AND 600', name=op.f('ck_tests_duration_range')),
    sa.ForeignKeyConstraint(['group_id'], ['groups.id'], name=op.f('fk_tests_group_id_groups')),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name=op.f('fk_tests_owner_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tests'))
    )
    op.create_index(op.f('ix_tests_group_id'), 'tests', ['group_id'], unique=False)
    op.create_index(op.f('ix_tests_owner_id'), 'tests', ['owner_id'], unique=False)
    op.create_table('test_questions',
    sa.Column('test_id', sa.Uuid(), nullable=False),
    sa.Column('question_id', sa.Uuid(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['question_id'], ['questions.id'], name=op.f('fk_test_questions_question_id_questions')),
    sa.ForeignKeyConstraint(['test_id'], ['tests.id'], name=op.f('fk_test_questions_test_id_tests'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('test_id', 'question_id', name=op.f('pk_test_questions'))
    )
    op.create_index(op.f('ix_test_questions_question_id'), 'test_questions', ['question_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_test_questions_question_id'), table_name='test_questions')
    op.drop_table('test_questions')
    op.drop_index(op.f('ix_tests_owner_id'), table_name='tests')
    op.drop_index(op.f('ix_tests_group_id'), table_name='tests')
    op.drop_table('tests')
