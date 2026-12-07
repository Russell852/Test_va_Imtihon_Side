"""Add attempts and answers

Revision ID: a1e1878990e4
Revises: 15dbfd165330
Create Date: 2026-12-05 23:40:05.405907

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel  # noqa: F401  (autogenerate emits sqlmodel.sql.sqltypes.AutoString)


# revision identifiers, used by Alembic.
revision: str = 'a1e1878990e4'
down_revision: Union[str, Sequence[str], None] = '15dbfd165330'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('attempts',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('test_id', sa.Uuid(), nullable=False),
    sa.Column('attempt_no', sa.Integer(), nullable=False),
    sa.Column('question_ids', sa.ARRAY(sa.Uuid()), nullable=False),
    sa.Column('seed', sa.Integer(), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deadline_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('status', sqlmodel.sql.sqltypes.AutoString(length=16), nullable=False),
    sa.Column('score', sa.Integer(), nullable=True),
    sa.Column('max_score', sa.Integer(), nullable=True),
    sa.CheckConstraint("status IN ('in_progress', 'submitted', 'expired')", name=op.f('ck_attempts_status')),
    sa.ForeignKeyConstraint(['test_id'], ['tests.id'], name=op.f('fk_attempts_test_id_tests'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_attempts_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_attempts'))
    )
    op.create_index(op.f('ix_attempts_test_id'), 'attempts', ['test_id'], unique=False)
    op.create_index('ix_attempts_user_id_submitted_at', 'attempts', ['user_id', 'submitted_at'], unique=False)
    op.create_index('uq_attempts_one_open', 'attempts', ['test_id', 'user_id'], unique=True, postgresql_where=sa.text("status = 'in_progress'"))
    op.create_table('attempt_answers',
    sa.Column('attempt_id', sa.Uuid(), nullable=False),
    sa.Column('question_id', sa.Uuid(), nullable=False),
    sa.Column('selected_option_id', sa.Uuid(), nullable=False),
    sa.Column('answered_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('is_correct', sa.Boolean(), nullable=True),
    sa.ForeignKeyConstraint(['attempt_id'], ['attempts.id'], name=op.f('fk_attempt_answers_attempt_id_attempts'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['question_id'], ['questions.id'], name=op.f('fk_attempt_answers_question_id_questions')),
    sa.ForeignKeyConstraint(['selected_option_id'], ['question_options.id'], name=op.f('fk_attempt_answers_selected_option_id_question_options')),
    sa.PrimaryKeyConstraint('attempt_id', 'question_id', name=op.f('pk_attempt_answers'))
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('attempt_answers')
    op.drop_index('uq_attempts_one_open', table_name='attempts', postgresql_where=sa.text("status = 'in_progress'"))
    op.drop_index('ix_attempts_user_id_submitted_at', table_name='attempts')
    op.drop_index(op.f('ix_attempts_test_id'), table_name='attempts')
    op.drop_table('attempts')
