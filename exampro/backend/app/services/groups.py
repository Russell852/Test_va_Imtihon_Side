import secrets
import uuid

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.errors import AppError
from app.db.models import Group, GroupMember, User, UserRole
from app.schemas.common import Page
from app.schemas.group import GroupCreate, GroupDetail, GroupRead, JoinGroupIn, MemberRead

# No 0/O/1/I/L, so codes are easy to read aloud and type.
_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
_CODE_LENGTH = 8


def _new_invite_code(session: Session) -> str:
    for _ in range(10):
        code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(_CODE_LENGTH))
        if not session.exec(select(Group.id).where(Group.invite_code == code)).first():
            return code
    raise AppError("CONFLICT", status=409, detail="Could not generate a unique invite code")


def _member_count():
    return (
        select(func.count())
        .select_from(GroupMember)
        .where(GroupMember.group_id == Group.id)
        .correlate(Group)
        .scalar_subquery()
    )


def _to_read(group: Group, owner_name: str, member_count: int, viewer: User) -> GroupRead:
    return GroupRead(
        id=group.id,
        name=group.name,
        owner_name=owner_name,
        member_count=member_count,
        invite_code=group.invite_code if group.owner_id == viewer.id else None,
        created_at=group.created_at,
    )


def _get_owned(session: Session, user: User, group_id: uuid.UUID) -> Group:
    group = session.get(Group, group_id)
    if group is None:
        raise AppError("NOT_FOUND", status=404, detail="Group not found")
    if group.owner_id != user.id:
        raise AppError("FORBIDDEN", status=403, detail="Not the owner of this group")
    return group


def _read_one(session: Session, group: Group, viewer: User) -> GroupRead:
    owner_name = session.exec(select(User.full_name).where(User.id == group.owner_id)).one()
    count = session.exec(
        select(func.count()).select_from(GroupMember).where(GroupMember.group_id == group.id)
    ).one()
    return _to_read(group, owner_name, count, viewer)


def create_group(session: Session, teacher: User, data: GroupCreate) -> GroupRead:
    group = Group(name=data.name, owner_id=teacher.id, invite_code=_new_invite_code(session))
    session.add(group)
    session.commit()
    session.refresh(group)
    return _to_read(group, teacher.full_name, 0, teacher)


def list_groups(session: Session, user: User, limit: int, offset: int) -> Page[GroupRead]:
    """Teacher: own groups. Student: groups they joined."""
    # Build the 3-column select up front: SQLModel returns plain Group objects
    # (not rows) for a select(Group) even after add_columns().
    stmt = select(Group, User.full_name, _member_count()).join(User, User.id == Group.owner_id)
    count_stmt = select(func.count()).select_from(Group)
    if user.role == UserRole.teacher:
        stmt = stmt.where(Group.owner_id == user.id)
        count_stmt = count_stmt.where(Group.owner_id == user.id)
    else:
        member_of = Group.id.in_(select(GroupMember.group_id).where(GroupMember.user_id == user.id))
        stmt = stmt.where(member_of)
        count_stmt = count_stmt.where(member_of)

    total = session.exec(count_stmt).one()
    stmt = stmt.order_by(Group.created_at.desc(), Group.id).limit(limit).offset(offset)
    items = [_to_read(g, owner, count, user) for g, owner, count in session.exec(stmt).all()]
    return Page[GroupRead](items=items, total=total)


def get_group(session: Session, teacher: User, group_id: uuid.UUID) -> GroupDetail:
    group = _get_owned(session, teacher, group_id)
    rows = session.exec(
        select(GroupMember.user_id, User.full_name, User.email, GroupMember.joined_at)
        .join(User, User.id == GroupMember.user_id)
        .where(GroupMember.group_id == group.id)
        .order_by(User.full_name)
    ).all()
    members = [MemberRead(user_id=u, full_name=n, email=e, joined_at=j) for u, n, e, j in rows]
    base = _to_read(group, teacher.full_name, len(members), teacher)
    return GroupDetail(**base.model_dump(), members=members)


def join_group(session: Session, student: User, data: JoinGroupIn) -> GroupRead:
    code = data.invite_code.strip().upper()
    group = session.exec(select(Group).where(Group.invite_code == code)).first()
    if group is None:
        raise AppError("INVALID_INVITE_CODE", status=404, detail="No group with this invite code")
    if session.get(GroupMember, (group.id, student.id)):
        raise AppError("ALREADY_MEMBER", status=409, detail="Already a member of this group")
    session.add(GroupMember(group_id=group.id, user_id=student.id))
    try:
        session.commit()
    except IntegrityError as exc:  # double click: two joins at once
        session.rollback()
        raise AppError("ALREADY_MEMBER", status=409, detail="Already a member of this group") from exc
    return _read_one(session, group, student)


def regenerate_invite_code(session: Session, teacher: User, group_id: uuid.UUID) -> GroupRead:
    group = _get_owned(session, teacher, group_id)
    group.invite_code = _new_invite_code(session)
    session.add(group)
    session.commit()
    session.refresh(group)
    return _read_one(session, group, teacher)
