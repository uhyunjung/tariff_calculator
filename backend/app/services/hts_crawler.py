"""
HTS USITC crawler: fetch page, parse result, extract tariff rate.
https://hts.usitc.gov/search?query=8708295160

Uses sync Playwright in a thread pool so Windows asyncio subprocess issues are avoided.
"""
import logging
import re
import asyncio
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger("uvicorn.error")

HTS_SEARCH_URL = "https://hts.usitc.gov/search"
DEFAULT_TIMEOUT_MS = 15000

_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="hts_crawler")


def _fetch_hts_rate_sync(hts_code: str) -> dict | None:
    """Sync Playwright in a thread — avoids asyncio.create_subprocess_exec on main loop (Windows)."""
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

    query = re.sub(r"[^0-9]", "", hts_code.strip())[:10]
    if not query:
        return None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f"{HTS_SEARCH_URL}?query={query}", timeout=DEFAULT_TIMEOUT_MS)
            page.wait_for_load_state("networkidle")
            import time
            time.sleep(1.5)
            content = page.content()
            logger.info(f"content: {content}")
            rate, description = _parse_hts_page(content, query)
            browser.close()
            if rate is not None:
                return {"base_rate": float(rate), "description": description}
            return None
    except (PlaywrightTimeout, NotImplementedError, Exception):
        return None


async def fetch_hts_rate(hts_code: str) -> dict | None:
    """
    Returns {"base_rate": float, "description": str | None} or None if not found/failed.
    Runs sync Playwright in a thread pool to avoid Windows asyncio subprocess errors.
    """
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_executor, _fetch_hts_rate_sync, hts_code)


def _parse_hts_page(html: str, query: str) -> tuple[float | None, str | None]:
    """
    Parse USITC search result page for duty rate and description.
    Fallback: look for percentage patterns and first table row.
    """
    import re

    # Common patterns: "2.5%", "Free", "No duty"
    rate = None
    desc = None

    # Percentage: e.g. 2.5% or 25%
    pct = re.search(r"(\d+\.?\d*)\s*%", html)
    if pct:
        rate = float(pct.group(1))

    # "Free" or "No duty"
    if "free" in html.lower() or "no duty" in html.lower():
        if rate is None:
            rate = 0.0

    # Try to get description from table/cell near the code
    # Many gov sites use <td> or <span> with the code and description
    desc_match = re.search(
        r"<td[^>]*>[\s\S]*?" + re.escape(query)[:6] + r"[\s\S]*?</td>",
        html,
        re.IGNORECASE | re.DOTALL,
    )
    if desc_match:
        text = re.sub(r"<[^>]+>", " ", desc_match.group(0))
        text = re.sub(r"\s+", " ", text).strip()[:300]
        if text:
            desc = text

    return (rate, desc or None)
