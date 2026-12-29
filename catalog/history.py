from redis.asyncio import Redis

HISTORY_LIMIT = 5
HISTORY_TTL_SECONDS = 7 * 24 * 60 * 60


def history_key(user_id: int) -> str:
    return f"catalog:searches:{user_id}"


async def record_search(redis: Redis, user_id: int, query: str) -> None:
    key = history_key(user_id)
    # MULTI/EXEC выполняет четыре команды вместе, даже если пользователь ищет из двух вкладок.
    async with redis.pipeline(transaction=True) as batch:
        batch.lrem(key, 0, query)
        batch.lpush(key, query)
        batch.ltrim(key, 0, HISTORY_LIMIT - 1)
        batch.expire(key, HISTORY_TTL_SECONDS)
        await batch.execute()


async def recent_searches(redis: Redis, user_id: int) -> list[str]:
    return await redis.lrange(history_key(user_id), 0, HISTORY_LIMIT - 1)
