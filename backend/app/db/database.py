import logging
import os
import asyncpg
from contextlib import asynccontextmanager
from app.config import Settings

logger = logging.getLogger("uvicorn.error")
_settings = Settings()
_pool: asyncpg.Pool | None = None


async def get_pool() -> asyncpg.Pool | None:
    global _pool
    if _pool is None and _settings.database_url:
        try:
            _pool = await asyncpg.create_pool(
                _settings.database_url,
                min_size=1,
                max_size=5,
                command_timeout=10,
            )
        except Exception as e:
            logger.warning(
                "DB connection failed (getaddrinfo/connection). Check DATABASE_URL host. App will run without DB: %s",
                e,
            )
            _pool = None
    return _pool


@asynccontextmanager
async def get_conn():
    pool = await get_pool()
    if pool is None:
        yield None
        return
    async with pool.acquire() as conn:
        yield conn


async def close_pool():
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


async def get_hts_from_db(hts_code: str) -> dict | None:
    """Return { base_rate, description } or None. On DB error (e.g. table missing), returns None so crawler can run."""
    pool = await get_pool()
    if not pool:
        return None
    normalized = hts_code.strip().replace(" ", "")
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT base_rate, description FROM hts_codes WHERE hts_code = $1",
                normalized,
            )
            if row:
                return {"base_rate": float(row["base_rate"]), "description": row["description"]}
            row = await conn.fetchrow(
                "SELECT base_rate, description FROM hts_codes WHERE REPLACE(hts_code, '.', '') = $1",
                normalized.replace(".", ""),
            )
            if row:
                return {"base_rate": float(row["base_rate"]), "description": row["description"]}
    except Exception as e:
        logger.warning("get_hts_from_db failed (will try crawler): %s", e)
    return None


async def save_hts(hts_code: str, base_rate: float, description: str | None = None) -> None:
    pool = await get_pool()
    if not pool:
        return
    normalized = hts_code.strip().replace(" ", "")
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO hts_codes (hts_code, base_rate, description, updated_at)
                VALUES ($1, $2, $3, NOW())
                ON CONFLICT (hts_code) DO UPDATE SET
                    base_rate = EXCLUDED.base_rate,
                    description = COALESCE(EXCLUDED.description, hts_codes.description),
                    updated_at = NOW()
                """,
                normalized,
                base_rate,
                description,
            )
    except Exception as e:
        logger.warning("save_hts failed (result still returned): %s", e)
