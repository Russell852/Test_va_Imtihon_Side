from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, StringConstraints

T = TypeVar("T")

# Trimmed, non-empty text.
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Page(BaseModel, Generic[T]):
    """List response: {"items": [...], "total": n}."""

    items: list[T]
    total: int
