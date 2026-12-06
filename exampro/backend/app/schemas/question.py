import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Difficulty = Literal["easy", "medium", "hard"]
QuestionVisibility = Literal["private", "public"]
QuestionScope = Literal["mine", "public"]

QuestionText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
OptionText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
# Optional text: empty after trimming is stored as NULL (see services/questions.py).
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
Topic = Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)]


class OptionIn(BaseModel):
    text: OptionText
    is_correct: bool = False


class QuestionIn(BaseModel):
    """Create and full update (PUT replaces all options)."""

    text: QuestionText
    explanation: OptionalText | None = None
    topic: Topic | None = None
    difficulty: Difficulty = "medium"
    points: int = Field(default=1, ge=1, le=100)
    visibility: QuestionVisibility = "private"
    # Exactly one must be correct: checked in the service (INVALID_OPTIONS).
    options: list[OptionIn] = Field(min_length=2, max_length=6)


class OptionRead(BaseModel):
    id: uuid.UUID
    text: str
    is_correct: bool
    position: int


class QuestionRead(BaseModel):
    """Teacher-facing only. Students never receive this schema (it has is_correct)."""

    id: uuid.UUID
    owner_id: uuid.UUID
    owner_name: str
    is_mine: bool
    type: str
    text: str
    explanation: str | None
    topic: str | None
    difficulty: str
    points: int
    visibility: str
    created_at: datetime
    options: list[OptionRead]
