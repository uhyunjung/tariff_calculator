# Tariff Calculator

US import duty calculator: **base tariff + additional tariff** by HTS code.  
Design inspired by [Flexport Tariff Simulator](https://tariffs.flexport.com/).

- **Frontend:** Next.js (Vercel)
- **Backend:** Python FastAPI (Render)
- **Crawler:** Playwright (HTS [USITC](https://hts.usitc.gov/search))
- **AI:** OpenAI GPT (HTS recommendation, tariff explanation)
- **DB:** PostgreSQL (Supabase)

## Structure

```
tariff_calculator/
├── frontend/          # Next.js app
│   ├── app/
│   │   ├── components/ # TariffCalculator, HTSRecommender, ExplainTariff
│   │   ├── lib/api.ts
│   │   └── page.tsx
│   └── package.json
├── backend/           # FastAPI
│   ├── app/
│   │   ├── db/        # Supabase/PostgreSQL, get/save HTS
│   │   ├── routers/   # /api/calculate, /api/hts, /api/recommend-hts, /api/explain-tariff
│   │   └── services/  # hts_crawler (Playwright), gpt_service
│   ├── main.py
│   └── requirements.txt
└── README.md
```

## Features

1. **Tariff Simulator** – Input HTS code, value (USD), country, optional additional %. Get base duty + additional duty = total.
2. **HTS Lookup** – DB first; if missing, crawl [hts.usitc.gov](https://hts.usitc.gov/search?query=8708295160) (parse + save).
3. **HTS Recommendation** – Product description → GPT suggests HTS codes.
4. **Tariff Explanation** – HTS code → GPT explains the code and typical duties.

## Setup

### Backend (Python / Render)

1. **Env**
   - Copy `backend/.env.example` to `backend/.env`.
   - `DATABASE_URL`: Supabase PostgreSQL connection string.
   - `OPENAI_API_KEY`: OpenAI API key.
   - `CORS_ORIGINS`: e.g. `http://localhost:3000,https://your-app.vercel.app`.

2. **DB**
   - In Supabase SQL Editor run the `CREATE TABLE` from `backend/app/db/models.py` (the `HTS_TABLE_SQL` string), or:
   - From repo root: `cd backend && python -m scripts.init_db` (with `DATABASE_URL` set).

3. **Playwright** (for HTS crawler)
   - Local: `playwright install chromium`
   - Render: use a Dockerfile that installs Playwright and Chromium, or a build command that runs `playwright install chromium`.

4. **백엔드 서버 실행 (로컬)**
   - `tariff_calculator` 폴더 기준으로 진행합니다.
   - **가상환경 만들기 (최초 1회)**  
     `backend`로 이동한 뒤 venv 생성 및 의존성 설치:
     ```bash
     cd backend
     python -m venv .venv
     ```
   - **가상환경 활성화**
     - **활성화 여부**
       `echo $env:VIRTUAL_ENV`
     - **Windows (PowerShell):**  
       `.\.venv\Scripts\Activate.ps1`
     - **Windows (CMD):**  
       `.venv\Scripts\activate.bat`
     - **macOS / Linux:**  
       `source .venv/bin/activate`
   - **의존성 설치 (최초 1회)**  
     활성화된 가상환경에서:
     ```bash
     pip install -r requirements.txt
     ```
   - **서버 실행**  
     가상환경이 활성화된 상태에서:
     ```bash
     uvicorn main:app --reload --host 0.0.0.0 --port 8000
     uvicorn main:app --reload
     ```
     - API: http://localhost:8000  
     - API 문서: http://localhost:8000/docs

### Frontend (Next.js / Vercel)

1. **Env**
   - Copy `frontend/.env.local.example` to `frontend/.env.local`.
   - `NEXT_PUBLIC_API_URL`: Backend URL (e.g. `http://localhost:8000` or your Render URL).

2. **Run**
   - `cd frontend && npm install && npm run dev` → http://localhost:3000

### Deploy

- **Frontend:** Vercel – connect `frontend` folder, set `NEXT_PUBLIC_API_URL` to Render backend URL.
- **Backend:** Render – connect `backend`, set env vars, use `uvicorn main:app --host 0.0.0.0 --port $PORT`. For Playwright, use a Docker image that includes Chromium or install it in the build step.

## API (Backend)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/calculate?hts_code=&value_usd=&country=&additional_tariff_pct=` | Base + additional duty |
| GET | `/api/hts/{hts_code}` | Get base rate (DB or crawler) |
| POST | `/api/recommend-hts` | Body: `{ "product_description": "..." }` → HTS suggestions |
| GET | `/api/explain-tariff?hts_code=` | Plain-language tariff explanation |

## Reference

- [Flexport Tariff Simulator](https://tariffs.flexport.com/)
- [USITC HTS Search](https://hts.usitc.gov/search?query=8708295160)
