import json
from pathlib import Path
from typing import TypedDict

BOOKS_PATH = Path(__file__).resolve().parents[1] / "books.json"


class DemoBook(TypedDict):
    id: int
    title: str
    author: str
    year: int
    genre: str


def load_demo_books(path: Path = BOOKS_PATH) -> list[DemoBook]:
    with path.open(encoding="utf-8") as file:
        rows = json.load(file)

    # Первые десять исходных записей образуют начальную подборку каталога.
    demo_ids = set(range(1, 11))
    return sorted((row for row in rows if row["id"] in demo_ids), key=lambda row: row["id"])
