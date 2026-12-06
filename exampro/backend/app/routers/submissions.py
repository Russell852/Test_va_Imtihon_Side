import uuid

from fastapi import APIRouter

from app.core.deps import CurrentUser, SessionDep, StudentUser
from app.schemas.submission import SubmissionRead
from app.services import submissions as submissions_service

router = APIRouter(prefix="/api/v1/submissions", tags=["submissions"])


# The client polls this every 1-2 s until status == "done".
@router.get("/{submission_id}", response_model=SubmissionRead)
def get_submission(submission_id: uuid.UUID, session: SessionDep, user: CurrentUser) -> SubmissionRead:
    return submissions_service.get_submission(session, user, submission_id)


# The author stops a queued or running submission (verdict "cancelled", not scored).
@router.post("/{submission_id}/cancel", response_model=SubmissionRead)
def cancel_submission(submission_id: uuid.UUID, session: SessionDep, student: StudentUser) -> SubmissionRead:
    return submissions_service.cancel_submission(session, student, submission_id)
