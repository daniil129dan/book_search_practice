from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing_extensions import TypedDict

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Genre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Year = Annotated[int, Field(strict=True, ge=1, le=2100)]
Sort = Literal["year_desc", "year_asc", "title"]
Role = Literal["user", "admin"]


class BookCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title
    author: Name
    year: Year
    genre: Genre


class Book(BookCreate):
    id: int


class BookPatch(TypedDict, total=False):
    """Каждый ключ можно опустить. Если ключ передан, его значение проверяется."""

    __pydantic_config__ = ConfigDict(extra="forbid")

    title: Title
    author: Name
    year: Year
    genre: Genre


class BookPage(BaseModel):
    items: list[Book]
    total: int
    limit: int
    offset: int


class Author(BaseModel):
    id: int
    name: str
    book_count: int


class User(BaseModel):
    id: int
    username: str
    role: Role


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
