"""Точка входа нового API. Оригинальный JSON-прототип расположен в main.py."""

import logging
import os
from contextlib import asynccontextmanager
from secrets import token_urlsafe
from typing import Annotated

import jwt
from fastapi import Body, Depends, FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from psycopg import AsyncConnection
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from redis.asyncio import Redis
from redis.exceptions import RedisError
from starlette.concurrency import run_in_threadpool

from . import books, history
from .schemas import Author, Book, BookCreate, BookPage, BookPatch, Sort, Token, User
from .security import issue_token, password_hash, token_user_id
from .seed import seed_demo_data

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.secret = os.environ["JWT_SECRET"]
    if len(app.state.secret.encode()) < 32:
        raise RuntimeError("JWT_SECRET должен содержать минимум 32 байта.")
    app.state.dummy_hash = await run_in_threadpool(password_hash.hash, token_urlsafe(24))
    connection_info = make_conninfo(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )
    pool = AsyncConnectionPool(
        connection_info,
        kwargs={"row_factory": dict_row, "autocommit": True},
        min_size=1,
        max_size=8,
        open=False,
    )
    redis = Redis.from_url(
        os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0"),
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    async with pool, redis:
        await pool.wait(timeout=15)
        async with pool.connection() as conn:
            await seed_demo_data(conn)
        app.state.pool = pool
        app.state.redis = redis
        yield


app = FastAPI(title="Книжная полка", version="1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "CORS_ORIGINS", "http://localhost:4173,http://localhost:5173"
    ).split(","),
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


async def get_conn(request: Request):
    async with request.app.state.pool.connection() as conn:
        yield conn


Db = Annotated[AsyncConnection, Depends(get_conn)]


def unauthorized(message: str = "Войдите с действующим токеном") -> HTTPException:
    return HTTPException(401, message, headers={"WWW-Authenticate": "Bearer"})


async def optional_user(
    request: Request,
    token: Annotated[str | None, Depends(oauth2)],
) -> User | None:
    if token is None:
        if "authorization" in request.headers:
            raise unauthorized()
        return None

    try:
        user_id = token_user_id(token, request.app.state.secret)
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized() from None

    async with request.app.state.pool.connection() as conn:
        cursor = await conn.execute("SELECT id, username, role FROM users WHERE id = %s", (user_id,))
        row = await cursor.fetchone()
    if row is None:
        raise unauthorized()
    return User.model_validate(row)


async def require_user(user: Annotated[User | None, Depends(optional_user)]) -> User:
    if user is None:
        raise unauthorized()
    return user


async def require_admin(user: Annotated[User, Depends(require_user)]) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Требуется роль администратора")
    return user


CurrentUser = Annotated[User, Depends(require_user)]
Admin = Annotated[User, Depends(require_admin)]
BookId = Annotated[int, Path(gt=0)]


@app.get("/health", include_in_schema=False)
async def health(conn: Db) -> dict[str, str]:
    await conn.execute("SELECT 1")
    return {"status": "ok"}


@app.post("/auth/token", tags=["Вход"])
async def login(
    credentials: Annotated[OAuth2PasswordRequestForm, Depends()],
    request: Request,
    response: Response,
) -> Token:
    invalid_login = "Неверное имя пользователя или пароль"
    if (
        len(credentials.username) > 50
        or len(credentials.password) > 1024
        or "\x00" in credentials.username
    ):
        raise unauthorized(invalid_login)

    async with request.app.state.pool.connection() as conn:
        cursor = await conn.execute(
            "SELECT id, password_hash FROM users WHERE username = %s",
            (credentials.username,),
        )
        row = await cursor.fetchone()

    # Argon2 выполняет тяжёлую работу в потоке, чтобы цикл событий мог принимать запросы.
    stored_hash = row["password_hash"] if row else request.app.state.dummy_hash
    valid = await run_in_threadpool(password_hash.verify, credentials.password, stored_hash)
    if row is None or not valid:
        raise unauthorized(invalid_login)
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=issue_token(row["id"], request.app.state.secret))


@app.get("/auth/me", tags=["Вход"])
async def profile(user: CurrentUser) -> User:
    return user


@app.get("/search-history", tags=["Поиск"])
async def search_history(request: Request, response: Response, user: CurrentUser) -> list[str]:
    response.headers["Cache-Control"] = "no-store"
    try:
        return await history.recent_searches(request.app.state.redis, user.id)
    except RedisError:
        raise HTTPException(503, "История поиска временно недоступна") from None


@app.get("/books", tags=["Книги"])
async def find_books(
    request: Request,
    response: Response,
    user: Annotated[User | None, Depends(optional_user)],
    conn: Db,
    q: Annotated[str, Query(max_length=120)] = "",
    genre: Annotated[str | None, Query(min_length=1, max_length=60)] = None,
    sort: Sort = "year_desc",
    limit: Annotated[int, Query(ge=1, le=50)] = 12,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
) -> BookPage:
    query = q.strip()
    page = await books.list_books(conn, query, genre, sort, limit, offset)
    if user and query and offset == 0:
        response.headers["Cache-Control"] = "no-store"
        try:
            await history.record_search(request.app.state.redis, user.id, query)
        except RedisError:
            logger.warning("Redis недоступен. Поисковый запрос не записан в историю.")
    return BookPage.model_validate(page)


@app.get("/books/{book_id}", tags=["Книги"])
async def read_book(book_id: BookId, conn: Db) -> Book:
    row = await books.get_book(conn, book_id)
    if row is None:
        raise HTTPException(404, "Книга не найдена")
    return Book.model_validate(row)


@app.post("/books", status_code=201, tags=["Книги"])
async def add_book(data: BookCreate, response: Response, _admin: Admin, conn: Db) -> Book:
    book = await books.create_book(conn, data)
    response.headers["Location"] = f"/books/{book.id}"
    return book


@app.put("/books/{book_id}", tags=["Книги"])
async def replace_book(book_id: BookId, data: BookCreate, _admin: Admin, conn: Db) -> Book:
    book = await books.update_book(conn, book_id, data.model_dump())
    if book is None:
        raise HTTPException(404, "Книга не найдена")
    return book


@app.patch("/books/{book_id}", tags=["Книги"])
async def edit_book(
    book_id: BookId, data: Annotated[BookPatch, Body()], _admin: Admin, conn: Db,
) -> Book:
    if not data:
        raise HTTPException(400, "Передайте хотя бы одно поле для изменения")
    book = await books.update_book(conn, book_id, data)
    if book is None:
        raise HTTPException(404, "Книга не найдена")
    return book


@app.delete("/books/{book_id}", status_code=204, tags=["Книги"])
async def remove_book(book_id: BookId, _admin: Admin, conn: Db) -> Response:
    if not await books.delete_book(conn, book_id):
        raise HTTPException(404, "Книга не найдена")
    return Response(status_code=204)


@app.get("/authors", tags=["Книги"])
async def authors(conn: Db) -> list[Author]:
    return await books.list_authors(conn)


@app.get("/genres", tags=["Книги"])
async def genres(conn: Db) -> list[str]:
    return await books.list_genres(conn)
