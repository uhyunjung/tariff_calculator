// 빈 값이면 같은 출처(/api/*) → Next API 프록시가 Python 백엔드로 전달 (CORS·URL 문제 방지)
export const API_BASE = (process.env.NEXT_PUBLIC_API_URL || '').trim();

function errorMessage(err: unknown, fallback: string): string {
  if (typeof err === 'string') return err;
  if (err && typeof err === 'object' && 'detail' in err) {
    const d = (err as { detail?: unknown }).detail;
    if (typeof d === 'string') return d;
    if (Array.isArray(d)) return d.map((e: { msg?: string }) => e?.msg).filter(Boolean).join(', ') || fallback;
  }
  return fallback;
}

export type TariffResult = {
  hts_code: string;
  description?: string;
  base_rate: number;
  additional_rate: number;
  total_rate: number;
  duty_amount: number;
  additional_duty_amount: number;
  total_duty: number;
  value_usd: number;
  explanation?: string;
};

export type HTSRecommendation = {
  hts_codes: { code: string; description: string; confidence?: number }[];
  explanation: string;
};

export async function calculateTariff(params: {
  hts_code: string;
  value_usd: number;
  country?: string;
  additional_tariff_pct?: number;
}): Promise<TariffResult> {
  const search = new URLSearchParams();
  search.set('hts_code', params.hts_code);
  search.set('value_usd', String(params.value_usd));
  if (params.country) search.set('country', params.country);
  if (params.additional_tariff_pct != null) search.set('additional_tariff_pct', String(params.additional_tariff_pct));
  const res = await fetch(`${API_BASE || ''}/api/calculate?${search}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(errorMessage(err, res.statusText || 'Calculation failed'));
  }
  return res.json();
}

export type AIProvider = 'openai' | 'gemini';

export const OPENAI_MODELS = ['gpt-4o-mini', 'gpt-4o', 'gpt-4-turbo', 'gpt-4', 'gpt-3.5-turbo'] as const;
export const GEMINI_MODELS = ['gemini-2.5-flash', 'gemini-2.5-flash-lite', 'gemini-2.5-pro'] as const;

export async function recommendHTS(
  productDescription: string,
  provider: AIProvider = 'openai',
  model?: string
): Promise<HTSRecommendation> {
  const res = await fetch(`${API_BASE || ''}/api/recommend-hts`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_description: productDescription, provider, model: model || undefined }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(errorMessage(err, res.statusText || 'Recommendation failed'));
  }
  return res.json();
}

export async function getTariffExplanation(
  htsCode: string,
  provider: AIProvider = 'openai',
  model?: string
): Promise<{ explanation: string }> {
  const params = new URLSearchParams({ hts_code: htsCode, provider });
  if (model) params.set('model', model);
  const res = await fetch(`${API_BASE || ''}/api/explain-tariff?${params}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(errorMessage(err, res.statusText || 'Explanation failed'));
  }
  return res.json();
}

export async function fetchOrLookupHTS(htsCode: string): Promise<{ base_rate: number; description?: string }> {
  const res = await fetch(`${API_BASE || ''}/api/hts/${encodeURIComponent(htsCode)}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(errorMessage(err, res.statusText || 'HTS lookup failed'));
  }
  return res.json();
}

/** USITC getRates raw JSON (code = digits only, e.g. 8708295160). */
export async function getHtsRates(code: string): Promise<unknown> {
  const params = new URLSearchParams({ code: code.trim() });
  const res = await fetch(`${API_BASE || ''}/api/hts-rates?${params}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(errorMessage(err, res.statusText || 'USITC getRates failed'));
  }
  return res.json();
}
