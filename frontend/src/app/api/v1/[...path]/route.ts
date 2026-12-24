import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const ALLOWED_METHODS = new Set(["GET", "POST"]);

async function proxyRequest(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  if (!ALLOWED_METHODS.has(request.method)) {
    return NextResponse.json({ detail: "Método no permitido" }, { status: 405 });
  }

  const { path } = await context.params;
  const safePath = (path || []).map((seg) => encodeURIComponent(seg)).join("/");
  const backendBase = (process.env.BACKEND_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  const queryString = request.nextUrl.search || "";
  const targetUrl = `${backendBase}/api/v1/${safePath}${queryString}`;

  try {
    const body = request.method === "POST" ? await request.text() : undefined;
    const upstream = await fetch(targetUrl, {
      method: request.method,
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...(request.headers.get("if-none-match")
          ? { "If-None-Match": request.headers.get("if-none-match")! }
          : {}),
        ...(request.headers.get("x-forwarded-for")
          ? { "X-Forwarded-For": request.headers.get("x-forwarded-for")! }
          : {}),
        ...(request.headers.get("x-hospital-access-key")
          ? { "X-Hospital-Access-Key": request.headers.get("x-hospital-access-key")! }
          : {}),
        ...(request.headers.get("x-pascal-license")
          ? { "X-Pascal-License": request.headers.get("x-pascal-license")! }
          : {}),
        ...(request.headers.get("x-pascal-opt-ticket")
          ? { "X-Pascal-Opt-Ticket": request.headers.get("x-pascal-opt-ticket")! }
          : {}),
      },
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(60_000),
    });

    const responseText = await upstream.text();
    const contentType = upstream.headers.get("content-type") || "application/json";
    return new NextResponse(responseText, {
      status: upstream.status,
      headers: {
        "Content-Type": contentType,
        ...(upstream.headers.get("etag")
          ? { ETag: upstream.headers.get("etag")! }
          : {}),
        ...(upstream.headers.get("cache-control")
          ? { "Cache-Control": upstream.headers.get("cache-control")! }
          : {}),
        ...(upstream.headers.get("retry-after")
          ? { "Retry-After": upstream.headers.get("retry-after")! }
          : {}),
        ...(upstream.headers.get("x-pascal-opt-ticket")
          ? { "X-Pascal-Opt-Ticket": upstream.headers.get("x-pascal-opt-ticket")! }
          : {}),
      },
    });
  } catch (err) {
    const isTimeout = err instanceof Error && (err.name === "TimeoutError" || err.name === "AbortError");
    return NextResponse.json(
      {
        detail: isTimeout
          ? "La consulta tardó demasiado al consultar fuentes externas. Intenta nuevamente en unos segundos."
          : "El motor farmacológico no está disponible en este momento.",
      },
      { status: isTimeout ? 504 : 502 },
    );
  }
}

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  return proxyRequest(request, context);
}

export async function POST(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  return proxyRequest(request, context);
}
