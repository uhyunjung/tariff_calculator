/**
 * Next.js API 프록시: /api/* 요청을 Python 백엔드로 전달.
 * - 1) CORS 없음 (브라우저는 같은 출처로만 요청)
 * - 2) 백엔드 URL은 NEXT_PUBLIC_API_URL 또는 BACKEND_URL (서버 전용) 사용
 * - 3) 에러 시 "Next API route에서 에러" 메시지로 원인 구분
 */
import { NextRequest, NextResponse } from 'next/server';

const BACKEND =
  (process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || '').trim() ||
  'http://localhost:8000';

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ path?: string[] }> }
) {
  return proxy(request, context, 'GET');
}

export async function POST(
  request: NextRequest,
  context: { params: Promise<{ path?: string[] }> }
) {
  return proxy(request, context, 'POST');
}

async function proxy(
  request: NextRequest,
  context: { params: Promise<{ path?: string[] }> },
  method: string
) {
  try {
    const { path = [] } = await context.params;
    const pathStr = Array.isArray(path) ? path.join('/') : path;
    const targetPath = pathStr ? `/api/${pathStr}` : '/api';
    const search = request.nextUrl.searchParams.toString();
    const url = `${BACKEND}${targetPath}${search ? `?${search}` : ''}`;

    const headers: HeadersInit = {};
    request.headers.forEach((value, key) => {
      if (
        key.toLowerCase() !== 'host' &&
        key.toLowerCase() !== 'connection'
      ) {
        headers[key] = value;
      }
    });

    const init: RequestInit = {
      method,
      headers,
    };
    if (method === 'POST' && request.body) {
      init.body = await request.text();
    }

    const res = await fetch(url, init);
    const contentType = res.headers.get('content-type') || '';
    const body = await res.text();
    const response = new NextResponse(body, {
      status: res.status,
      statusText: res.statusText,
    });
    if (contentType) response.headers.set('content-type', contentType);
    return response;
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    console.error('[Next API proxy error]', msg);
    return NextResponse.json(
      {
        detail: `Next API route에서 에러: 백엔드 연결 실패. (Python URL 확인: ${BACKEND}) ${msg}`,
      },
      { status: 502 }
    );
  }
}
