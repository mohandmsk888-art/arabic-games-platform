import asyncpg


_pool: asyncpg.Pool | None = None


async def connect_database(database_url: str | None) -> None:
    """Create the shared PostgreSQL pool when DATABASE_URL is configured."""
    global _pool
    if not database_url:
        return
    if _pool is None:
        _pool = await asyncpg.create_pool(
            dsn=database_url,
            min_size=1,
            max_size=5,
            command_timeout=30,
            server_settings={"application_name": "arabic-games-platform"},
        )


async def close_database() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def get_database_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("DATABASE_URL is not configured or the database is not connected")
    return _pool


async def database_is_ready() -> bool:
    if _pool is None:
        return False
    async with _pool.acquire() as connection:
        return await connection.fetchval("SELECT 1") == 1
