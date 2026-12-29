import os

from .books import create_book
from .demo_data import load_demo_books
from .schemas import BookCreate
from .security import password_hash


async def seed_demo_data(conn) -> None:
    async with conn.transaction():
        cursor = await conn.execute(
            """
            INSERT INTO seed_runs (name) VALUES (%s)
            ON CONFLICT DO NOTHING RETURNING name
            """,
            ("catalog-demo-v1",),
        )
        if await cursor.fetchone() is None:
            return

        for username, role, env_key in (
            ("admin", "admin", "ADMIN_PASSWORD"),
            ("reader", "user", "READER_PASSWORD"),
        ):
            await conn.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)",
                (username, password_hash.hash(os.environ[env_key]), role),
            )

        for row in load_demo_books():
            fields = {key: value for key, value in row.items() if key != "id"}
            await create_book(conn, BookCreate.model_validate(fields))
