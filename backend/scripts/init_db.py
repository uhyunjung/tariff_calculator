"""
Run once to create hts_codes table (e.g. on Supabase).
Set DATABASE_URL in .env then, from backend/: python -m scripts.init_db
"""
import asyncio
import os
import sys

# Run from backend/ so .env and app resolve
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(backend_dir)
sys.path.insert(0, backend_dir)

from app.config import Settings
from app.db.models import HTS_TABLE_SQL

async def main():
    import asyncpg
    s = Settings()
    if not s.database_url:
        print("Set DATABASE_URL in .env")
        return
    conn = await asyncpg.connect(s.database_url)
    await conn.execute(HTS_TABLE_SQL)
    await conn.close()
    print("Table hts_codes created.")

if __name__ == "__main__":
    asyncio.run(main())
