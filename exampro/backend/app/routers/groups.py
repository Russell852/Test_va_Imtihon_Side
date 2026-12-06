import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, SessionDep, StudentUser, TeacherUser
from app.schemas.common import Page
from app.schemas.group import GroupCreate, GroupDetail, GroupRead, JoinGroupIn
from app.services import groups as groups_service

router = APIRouter(prefix="/api/v1/groups", tags=["groups"])


@router.post("", response_model=GroupRead, status_code=201)
def create_group(data: GroupCreate, session: SessionDep, teacher: TeacherUser) -> GroupRead:
    return groups_service.create_group(session, teacher, data)


@router.get("", response_model=Page[GroupRead])
def list_groups(
    session: SessionDep,
    user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[GroupRead]:
    return groups_service.list_groups(session, user, limit, offset)


@router.post("/join", response_model=GroupRead)
def join_group(data: JoinGroupIn, session: SessionDep, student: StudentUser) -> GroupRead:
    return groups_service.join_group(session, student, data)


@router.get("/{group_id}", response_model=GroupDetail)
def get_group(group_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> GroupDetail:
    return groups_service.get_group(session, teacher, group_id)


@router.post("/{group_id}/regenerate-code", response_model=GroupRead)
def regenerate_code(group_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> GroupRead:
    return groups_service.regenerate_invite_code(session, teacher, group_id)
