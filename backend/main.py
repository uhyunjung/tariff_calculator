import asyncio
import logging
import sys
import traceback
from contextlib import asynccontextmanager
from datetime import datetime

# Windows: Playwright 등 서브프로세스 사용 시 ProactorEventLoop 필요 (기본이 아니면 NotImplementedError)
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import Settings
from app.db.database import close_pool
from app.routers import api

logger = logging.getLogger("uvicorn.error")
settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Debug: env path and OPENAI_API_KEY (remove key logging before production)
    from pathlib import Path
    _env = Path(__file__).resolve().parent / ".env"
    # logger.info("ENV file path: %s (exists: %s)", _env, _env.exists())
    key = (settings.openai_api_key or "").strip()
    # logger.info("OPENAI_API_KEY: %s", key or "NOT SET")
    yield
    await close_pool()


app = FastAPI(
    title="Tariff Calculator API",
    description="US import duty calculator: base + additional tariff by HTS code. HTS crawler, GPT recommendation & explanation.",
    version="0.1.0",
    lifespan=lifespan,
)

# 모든 API 호출 기록 (method, path, query, status) — 로그 레벨 관계없이 터미널에 출력
def _api_log(msg: str):
    logger.warning(msg)  # warning은 기본 로그 레벨에서도 출력됨
    print(msg, flush=True)

@app.middleware("http")
async def log_all_requests(request: Request, call_next):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    method = request.method
    path = request.url.path
    query = str(request.query_params) if request.query_params else ""
    _api_log(f"[API 호출 기록] {ts} {method} {path} | query={query or '(none)'} | (처리 중...)")
    try:
        response = await call_next(request)
        status = response.status_code
        _api_log(f"[API 호출 기록] {ts} {method} {path} | query={query or '(none)'} | status={status}")
        return response
    except Exception as e:
        _api_log(f"[API 호출 기록] {ts} {method} {path} | query={query or '(none)'} | error={e}")
        print(traceback.format_exc(), file=sys.stderr, flush=True)
        raise

# 로컬 개발: 어떤 주소로 프론트를 열어도 API 호출 가능 (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """미처리 예외를 로그 + stderr에 출력. HTTPException(404 등)은 그대로 전달."""
    if isinstance(exc, StarletteHTTPException):
        raise exc
    tb = traceback.format_exc()
    logger.error("Unhandled exception: %s\n%s", exc, tb)
    print("===== INTERNAL SERVER ERROR =====", file=sys.stderr)
    print(tb, file=sys.stderr)
    return JSONResponse(status_code=500, content={"detail": str(exc)})


@app.get("/")
async def root():
    return {"service": "Tariff Calculator API", "docs": "/docs"}
