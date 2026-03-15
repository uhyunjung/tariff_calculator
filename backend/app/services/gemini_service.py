"""
Gemini API: same HTS recommendation and tariff explanation as GPT, using Google Gemini.
"""
import asyncio
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger("uvicorn.error")

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _BACKEND_DIR / ".env"
if _ENV_FILE.exists():
    load_dotenv(_ENV_FILE, override=True)

# Lazy import so we don't require the package if only using OpenAI
_genai = None

def _get_genai():
    global _genai
    if _genai is None:
        import google.generativeai as genai
        _genai = genai
    return _genai


def _user_friendly_error(e: Exception) -> str:
    s = str(e).lower()
    if "gemini_api_key" in s or "not set" in s:
        return "Gemini API 키가 설정되지 않았습니다. .env에 GEMINI_API_KEY를 추가해 주세요."
    if "404" in s or "not found" in s or "not supported" in s:
        return "선택한 Gemini 모델을 사용할 수 없습니다. 화면에서 다른 모델(gemini-2.0-flash, gemini-1.5-flash 등)을 선택해 보세요."
    if "429" in s or "quota" in s or "resource_exhausted" in s:
        return "Gemini 사용 한도 초과입니다. 결제/할당량을 확인해 주세요."
    if "401" in s or "403" in s or "invalid" in s or "api key" in s:
        return "Gemini API 키가 올바르지 않습니다. .env의 GEMINI_API_KEY를 확인해 주세요."
    if "rate limit" in s:
        return "요청이 너무 많습니다. 잠시 후 다시 시도해 주세요."
    return f"일시적인 오류입니다: {e}"


def _gemini_generate_sync(prompt: str, model_name: str | None = None) -> str:
    """Synchronous Gemini call (run in thread)."""
    genai = _get_genai()
    key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not key:
        raise ValueError("GEMINI_API_KEY is not set")
    genai.configure(api_key=key)
    # v1beta: gemini-pro deprecated; use 2.0-flash or 1.5-flash
    name = (model_name or os.getenv("GEMINI_MODEL") or "gemini-2.5-flash").strip()
    model = genai.GenerativeModel(name)
    response = model.generate_content(prompt)
    if not response.text:
        raise ValueError("Empty response from Gemini")
    return response.text.strip()


async def recommend_hts(product_description: str, model: str | None = None) -> dict:
    """Same shape as GPT: { hts_codes: [...], explanation: str }."""
    prompt = f"""You are a customs and tariff expert. Given this product description, suggest up to 5 possible US Harmonized Tariff Schedule (HTS) codes that might apply. Format your response as JSON only, no markdown, with this exact structure:
{{ "hts_codes": [ {{ "code": "XXXX.XX.XX.XX", "description": "brief description", "confidence": 0.0 to 1.0 }} ], "explanation": "one short paragraph explaining your suggestions" }}

Product description: {product_description}
"""
    try:
        text = await asyncio.to_thread(_gemini_generate_sync, prompt, model)
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text.rsplit("```", 1)[0].strip()
        data = json.loads(text)
        return {
            "hts_codes": data.get("hts_codes", []),
            "explanation": data.get("explanation", ""),
        }
    except Exception as e:
        logger.exception("Gemini HTS recommendation failed: %s", e)
        return {
            "hts_codes": [],
            "explanation": _user_friendly_error(e),
        }


async def explain_tariff(hts_code: str, model: str | None = None) -> str:
    """Plain-language explanation of HTS code and duties."""
    prompt = f"""Explain in 2-3 short sentences what US Harmonized Tariff Schedule (HTS) code {hts_code} typically refers to and what kind of duty or treatment it usually gets when importing into the United States. Use simple language for a business importer."""
    try:
        return await asyncio.to_thread(_gemini_generate_sync, prompt, model)
    except Exception as e:
        logger.exception("Gemini explain tariff failed: %s", e)
        return _user_friendly_error(e)


def is_available() -> bool:
    """True if GEMINI_API_KEY is set."""
    return bool((os.getenv("GEMINI_API_KEY") or "").strip())
