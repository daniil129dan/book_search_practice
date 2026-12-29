"""Запросы к каталогу. Значения из HTTP передаются отдельно от SQL."""

from psycopg import sql

from .schemas import Book, BookCreate, BookPatch, Sort

BOOK_COLUMNS = "b.id, b.title, a.name AS author, b.year, b.genre"
BOOK_TABLES = "FROM books AS b INNER JOIN authors AS a ON a.id = b.author_id"

# В ORDER BY вставляется один из заранее известных фрагментов SQL.
ORDER_BY = {
    "year_desc": sql.SQL("b.year DESC, b.id"),
    "year_asc": sql.SQL("b.year ASC, b.id"),
    "title": sql.SQL("b.title ASC, b.id"),
}


async def list_books(conn, q: str, genre: str | None, sort: Sort, limit: int, offset: int):
    conditions = []
    params = []
    if q:
        # Ищем буквальную подстроку. %, _ и обратный слеш экранируются для LIKE.
        text = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{text}%"
        conditions.append(sql.SQL("(b.title ILIKE %s OR a.name ILIKE %s)"))
        params.extend([pattern, pattern])
    if genre is not None:
        conditions.append(sql.SQL("b.genre = %s"))
        params.append(genre)

    where = sql.SQL("WHERE ") + sql.SQL(" AND ").join(conditions) if conditions else sql.SQL("")
    count_query = sql.SQL("SELECT count(*) AS total {} {}").format(sql.SQL(BOOK_TABLES), where)
    page_query = sql.SQL("SELECT {} {} {} ORDER BY {} LIMIT %s OFFSET %s").format(
        sql.SQL(BOOK_COLUMNS), sql.SQL(BOOK_TABLES), where, ORDER_BY[sort],
    )

    # Обе выборки видят один снимок даже при параллельной записи в каталог.
    async with conn.transaction():
        await conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        count = await (await conn.execute(count_query, params)).fetchone()
        rows = await (await conn.execute(page_query, [*params, limit, offset])).fetchall()
    return {"items": rows, "total": count["total"], "limit": limit, "offset": offset}


async def get_book(conn, book_id: int, *, lock: bool = False):
    query = sql.SQL("SELECT {} {} WHERE b.id = %s").format(
        sql.SQL(BOOK_COLUMNS), sql.SQL(BOOK_TABLES),
    )
    if lock:
        query += sql.SQL(" FOR UPDATE OF b")
    return await (await conn.execute(query, (book_id,))).fetchone()


async def get_or_create_author(conn, name: str) -> int:
    cursor = await conn.execute(
        """
        INSERT INTO authors (name) VALUES (%s)
        ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name
        RETURNING id
        """,
        (name,),
    )
    author = await cursor.fetchone()
    return author["id"]


async def create_book(conn, data: BookCreate) -> Book:
    # Автор и книга сохраняются в одной транзакции.
    async with conn.transaction():
        author_id = await get_or_create_author(conn, data.author)
        cursor = await conn.execute(
            "INSERT INTO books (author_id, title, year, genre) VALUES (%s, %s, %s, %s) RETURNING id",
            (author_id, data.title, data.year, data.genre),
        )
        row = await cursor.fetchone()
    return Book(id=row["id"], **data.model_dump())


async def update_book(conn, book_id: int, changes: BookPatch) -> Book | None:
    async with conn.transaction():
        current = await get_book(conn, book_id, lock=True)
        if current is None:
            return None

        # PATCH меняет переданные поля. Блокировка защищает от потери соседних изменений.
        book = Book.model_validate({**current, **changes})
        author_id = await get_or_create_author(conn, book.author)
        await conn.execute(
            "UPDATE books SET author_id = %s, title = %s, year = %s, genre = %s WHERE id = %s",
            (author_id, book.title, book.year, book.genre, book.id),
        )
    return book


async def delete_book(conn, book_id: int) -> bool:
    cursor = await conn.execute("DELETE FROM books WHERE id = %s", (book_id,))
    return cursor.rowcount == 1


async def list_authors(conn):
    cursor = await conn.execute(
        """
        SELECT a.id, a.name, count(b.id) AS book_count
        FROM authors AS a LEFT JOIN books AS b ON a.id = b.author_id
        GROUP BY a.id ORDER BY a.name, a.id
        """
    )
    return await cursor.fetchall()


async def list_genres(conn) -> list[str]:
    cursor = await conn.execute("SELECT DISTINCT genre FROM books ORDER BY genre")
    return [row["genre"] for row in await cursor.fetchall()]
