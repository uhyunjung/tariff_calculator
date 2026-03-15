"""
GPT API: HTS recommendation from product description, and tariff explanation for HTS code.
"""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI

logger = logging.getLogger("uvicorn.error")

# Load .env from backend/ so OPENAI_API_KEY is always available
_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _BACKEND_DIR / ".env"
if _ENV_FILE.exists():
    load_dotenv(_ENV_FILE, override=True)

_client: AsyncOpenAI | None = None


def _user_friendly_error(e: Exception) -> str:
    """Turn OpenAI/API errors into a short message for the user."""
    s = str(e).lower()
    if "429" in s or "quota" in s or "insufficient_quota" in s:
        return "OpenAI 사용 한도 초과입니다. 결제 정보를 확인해 주세요: https://platform.openai.com/account/billing"
    if "401" in s or "incorrect api key" in s or "invalid" in s:
        return "OpenAI API 키가 올바르지 않습니다. .env의 OPENAI_API_KEY를 확인해 주세요."
    if "rate limit" in s:
        return "요청이 너무 많습니다. 잠시 후 다시 시도해 주세요."
    return f"일시적인 오류입니다: {e}"


def _get_client() -> AsyncOpenAI | None:
    global _client
    key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if _client is None and key:
        _client = AsyncOpenAI(api_key=key)
    return _client


async def recommend_hts(product_description: str, model: str | None = None) -> dict:
    """
    Returns { "hts_codes": [ { "code", "description", "confidence" } ], "explanation": str }.
    """
    client = _get_client()
    if not client:
        return {
            "hts_codes": [],
            "explanation": "HTS recommendation is not configured (missing OPENAI_API_KEY).",
        }

    prompt = f"""You are a customs and tariff expert. Given this product description, suggest up to 5 possible US Harmonized Tariff Schedule (HTS) codes that might apply. Format your response as JSON only, no markdown, with this exact structure:
{{ "hts_codes": [ {{ "code": "XXXX.XX.XX.XX", "description": "brief description", "confidence": 0.0 to 1.0 }} ], "explanation": "one short paragraph explaining your suggestions" }}

Product description: {product_description}
"""
    model_name = (model or "").strip() or "gpt-4o-mini"

    try:
        r = await client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        text = (r.choices[0].message.content or "").strip()
        # Remove markdown code block if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text.rsplit("```", 1)[0].strip()
        import json
        data = json.loads(text)
        return {
            "hts_codes": data.get("hts_codes", []),
            "explanation": data.get("explanation", ""),
        }
    except Exception as e:
        logger.exception("HTS recommendation OpenAI call failed: %s", e)
        err_msg = _user_friendly_error(e)
        return {
            "hts_codes": [],
            "explanation": err_msg,
        }


async def explain_tariff(hts_code: str, model: str | None = None) -> str:
    """Return plain-language explanation of the HTS code and typical duties."""
    client = _get_client()
    if not client:
        return "Tariff explanation is not configured (missing OPENAI_API_KEY)."

    prompt = f"""Explain in 2-3 short sentences what US Harmonized Tariff Schedule (HTS) code {hts_code} typically refers to and what kind of duty or treatment it usually gets when importing into the United States. Use simple language for a business importer."""
    model_name = (model or "").strip() or "gpt-4o-mini"

    try:
        r = await client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return (r.choices[0].message.content or "").strip()
    except Exception as e:
        logger.exception("Explain tariff OpenAI call failed: %s", e)
        return _user_friendly_error(e)
