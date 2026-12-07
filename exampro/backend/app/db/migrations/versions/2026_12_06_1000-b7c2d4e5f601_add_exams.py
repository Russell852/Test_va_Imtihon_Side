"""Add exams, exam items, extra attempts, proctor events; attempts.exam_id

Revision ID: b7c2d4e5f601
Revises: a1e1878990e4
Create Date: 2026-12-06 10:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel  # noqa: F401  (AutoString)


# revision identifiers, used by Alembic.
revision: str = 'b7c2d4e5f601'
down_revision: Union[str, Sequence[str], None] = 'a1e1878990e4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('exams',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('owner_id', sa.Uuid(), nullable=False),
    sa.Column('group_id', sa.Uuid(), nullable=False),
    sa.Column('title', sqlmodel.sql.sqltypes.AutoString(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('duration_minutes', sa.Integer(), nullable=False),
    sa.Column('pass_percent', sa.Integer(), nullable=False),
    sa.Column('is_published', sa.Boolean(), nullable=False),
    sa.Column('shuffle', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('ends_at > starts_at', name=op.f('ck_exams_window')),
    sa.CheckConstraint('duration_minutes BETWEEN 1 AND 600', name=op.f('ck_exams_duration_range')),
    sa.CheckConstraint('pass_percent BETWEEN 0 AND 100', name=op.f('ck_exams_pass_percent_range')),
    sa.ForeignKeyConstraint(['group_id'], ['groups.id'], name=op.f('fk_exams_group_id_groups')),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name=op.f('fk_exams_owner_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_exams'))
    )
    op.create_index(op.f('ix_exams_owner_id'), 'exams', ['owner_id'], unique=False)
    op.create_index('ix_exams_group_id_starts_at', 'exams', ['group_id', 'starts_at'], unique=False)

    op.create_table('exam_items',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('exam_id', sa.Uuid(), nullable=False),
    sa.Column('question_id', sa.Uuid(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('points', sa.Integer(), nullable=False),
    sa.CheckConstraint('points > 0', name=op.f('ck_exam_items_points_positive')),
    sa.ForeignKeyConstraint(['exam_id'], ['exams.id'], name=op.f('fk_exam_items_exam_id_exams'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['question_id'], ['questions.id'], name=op.f('fk_exam_items_question_id_questions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_exam_items')),
    sa.UniqueConstraint('exam_id', 'question_id', name='uq_exam_items_exam_id_question_id')
    )
    op.create_index(op.f('ix_exam_items_exam_id'), 'exam_items', ['exam_id'], unique=False)
    op.create_index(op.f('ix_exam_items_question_id'), 'exam_items', ['question_id'], unique=False)

    op.create_table('exam_extra_attempts',
    sa.Column('exam_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('extra_count', sa.Integer(), nullable=False),
    sa.Column('granted_by', sa.Uuid(), nullable=False),
    sa.Column('granted_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint('extra_count BETWEEN 0 AND 20', name=op.f('ck_exam_extra_attempts_extra_count_range')),
    sa.ForeignKeyConstraint(['exam_id'], ['exams.id'], name=op.f('fk_exam_extra_attempts_exam_id_exams'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['granted_by'], ['users.id'], name=op.f('fk_exam_extra_attempts_granted_by_users'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_exam_extra_attempts_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('exam_id', 'user_id', name=op.f('pk_exam_extra_attempts'))
    )

    # attempts: practice OR exam
    op.add_column('attempts', sa.Column('exam_id', sa.Uuid(), nullable=True))
    op.alter_column('attempts', 'test_id', existing_type=sa.Uuid(), nullable=True)
    op.create_foreign_key(op.f('fk_attempts_exam_id_exams'), 'attempts', 'exams', ['exam_id'], ['id'])
    op.create_index(op.f('ix_attempts_exam_id'), 'attempts', ['exam_id'], unique=False)
    op.create_check_constraint(op.f('ck_attempts_one_target'), 'attempts', 'num_nonnulls(test_id, exam_id) = 1')
    op.create_index('uq_attempts_exam_one_open', 'attempts', ['exam_id', 'user_id'], unique=True, postgresql_where=sa.text("status = 'in_progress'"))
    op.create_unique_constraint('uq_attempts_exam_attempt_no', 'attempts', ['exam_id', 'user_id', 'attempt_no'])

    op.create_table('proctor_events',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('attempt_id', sa.Uuid(), nullable=False),
    sa.Column('kind', sqlmodel.sql.sqltypes.AutoString(length=16), nullable=False),
    sa.Column('client_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("kind IN ('tab_hidden', 'window_blur', 'fullscreen_exit', 'copy', 'paste', 'context_menu')", name=op.f('ck_proctor_events_kind')),
    sa.ForeignKeyConstraint(['attempt_id'], ['attempts.id'], name=op.f('fk_proctor_events_attempt_id_attempts'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_proctor_events'))
    )
    op.create_index(op.f('ix_proctor_events_attempt_id'), 'proctor_events', ['attempt_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_proctor_events_attempt_id'), table_name='proctor_events')
    op.drop_table('proctor_events')

    # Exam attempts cannot exist without exams.
    op.execute('DELETE FROM attempts WHERE exam_id IS NOT NULL')
    op.drop_constraint('uq_attempts_exam_attempt_no', 'attempts', type_='unique')
    op.drop_index('uq_attempts_exam_one_open', table_name='attempts', postgresql_where=sa.text("status = 'in_progress'"))
    op.drop_constraint(op.f('ck_attempts_one_target'), 'attempts', type_='check')
    op.drop_index(op.f('ix_attempts_exam_id'), table_name='attempts')
    op.drop_constraint(op.f('fk_attempts_exam_id_exams'), 'attempts', type_='foreignkey')
    op.alter_column('attempts', 'test_id', existing_type=sa.Uuid(), nullable=False)
    op.drop_column('attempts', 'exam_id')

    op.drop_table('exam_extra_attempts')
    op.drop_index(op.f('ix_exam_items_question_id'), table_name='exam_items')
    op.drop_index(op.f('ix_exam_items_exam_id'), table_name='exam_items')
    op.drop_table('exam_items')
    op.drop_index('ix_exams_group_id_starts_at', table_name='exams')
    op.drop_index(op.f('ix_exams_owner_id'), table_name='exams')
    op.drop_table('exams')
