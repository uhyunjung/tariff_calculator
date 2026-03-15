import logging
import re

import httpx
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel

from app.db.database import get_hts_from_db, save_hts

USITC_GET_RATES = "https://hts.usitc.gov/reststop/getRates"
from app.services.hts_crawler import fetch_hts_rate
from app.services.gpt_service import recommend_hts as gpt_recommend_hts, explain_tariff as gpt_explain_tariff
from app.services import gemini_service

logger = logging.getLogger("uvicorn.error")
router = APIRouter(prefix="/api", tags=["api"])


# ---- Calculate: base duty + additional tariff ----
@router.get("/calculate")
async def calculate(
    hts_code: str = Query(..., min_length=1),
    value_usd: float = Query(..., gt=0),
    country: str = Query("CN"),
    additional_tariff_pct: float | None = Query(None, ge=0, le=100),
):
    """Calculate total duty: base rate (from DB or crawler) + optional additional %."""
    try:
        base_rate, description = await _get_base_rate(hts_code)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("calculate _get_base_rate failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Server error while fetching rate: {e!s}")

    additional_rate = additional_tariff_pct or 0.0
    total_rate = base_rate + additional_rate

    duty_amount = round(value_usd * (base_rate / 100), 2)
    additional_duty_amount = round(value_usd * (additional_rate / 100), 2)
    total_duty = round(duty_amount + additional_duty_amount, 2)

    explanation = None
    if description:
        explanation = f"HTS {hts_code}: {description}"

    result = {
        "hts_code": hts_code,
        "description": description,
        "base_rate": base_rate,
        "additional_rate": additional_rate,
        "total_rate": total_rate,
        "duty_amount": duty_amount,
        "additional_duty_amount": additional_duty_amount,
        "total_duty": total_duty,
        "value_usd": value_usd,
        "explanation": explanation,
    }
    return result


async def _get_base_rate(hts_code: str) -> tuple[float, str | None]:
    """Get base rate from DB, else crawl USITC and save to DB."""
    row = await get_hts_from_db(hts_code)
    if row:
        return (row["base_rate"], row.get("description"))

    crawled = await fetch_hts_rate(hts_code)
    if crawled:
        await save_hts(hts_code, crawled["base_rate"], crawled.get("description"))
        return (crawled["base_rate"], crawled.get("description"))

    raise HTTPException(status_code=404, detail=f"HTS code not found: {hts_code}. Try adding it or use HTS Recommendation.")


def _digits_to_htsno(code: str) -> str:
    """Convert digits-only code to HTS dot format, e.g. 8708295160 -> 8708.29.51.60."""
    digits = re.sub(r"\D", "", code.strip())
    if not digits:
        return ""
    if len(digits) <= 4:
        return digits
    # 4.2.2.2 for 10 digits; 4.2.2 for 8; etc.
    parts = [digits[0:4]]
    i = 4
    while i < len(digits):
        parts.append(digits[i : i + 2] if i + 2 <= len(digits) else digits[i:])
        i += 2
    return ".".join(parts)


# ---- USITC getRates (raw JSON) ----
@router.get("/hts-rates")
async def get_hts_rates(code: str = Query(..., min_length=1)):
    """
    Call USITC getRates API and return JSON as-is.
    code: digits only (e.g. 8708295160) → htsno=8708.29.51.60, keyword=8708295160.
    """
    keyword = re.sub(r"\D", "", code.strip())[:20]
    if not keyword:
        raise HTTPException(status_code=400, detail="Invalid code: need at least one digit")
    htsno = _digits_to_htsno(keyword)
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(
                USITC_GET_RATES,
                params={"htsno": htsno, "keyword": keyword},
            )
            r.raise_for_status()
            return r.json()
    except httpx.HTTPStatusError as e:
        logger.warning("USITC getRates HTTP error: %s", e)
        raise HTTPException(status_code=e.response.status_code, detail="USITC getRates request failed")
    except Exception as e:
        logger.exception("USITC getRates failed: %s", e)
        raise HTTPException(status_code=502, detail=str(e))


# ---- HTS lookup (single code) ----
@router.get("/hts/{hts_code}")
async def get_hts(hts_code: str):
    """Get base rate and description for an HTS code (from DB or crawler)."""
    row = await get_hts_from_db(hts_code)
    if row:
        return {"base_rate": row["base_rate"], "description": row.get("description")}

    crawled = await fetch_hts_rate(hts_code)
    if crawled:
        await save_hts(hts_code, crawled["base_rate"], crawled.get("description"))
        return {"base_rate": crawled["base_rate"], "description": crawled.get("description")}

    raise HTTPException(status_code=404, detail=f"HTS code not found: {hts_code}")


# ---- AI: recommend HTS (OpenAI or Gemini) ----
class RecommendBody(BaseModel):
    product_description: str
    provider: str = "openai"  # "openai" | "gemini"
    model: str | None = None  # e.g. gpt-4o-mini, gemini-pro


@router.post("/recommend-hts")
async def recommend_hts(body: RecommendBody):
    """Suggest HTS codes from a product description. provider: openai or gemini; model: optional."""
    if (body.provider or "").lower() == "gemini":
        return await gemini_service.recommend_hts(body.product_description, body.model)
    return await gpt_recommend_hts(body.product_description, body.model)


# ---- AI: explain tariff (OpenAI or Gemini) ----
@router.get("/explain-tariff")
async def explain_tariff(
    hts_code: str = Query(..., min_length=1),
    provider: str = Query("openai"),
    model: str | None = Query(None),
):
    """Get a plain-language explanation of the HTS code and duties. provider and model optional."""
    if (provider or "").lower() == "gemini":
        explanation = await gemini_service.explain_tariff(hts_code, model)
    else:
        explanation = await gpt_explain_tariff(hts_code, model)
    return {"explanation": explanation}
