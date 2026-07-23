import { NextRequest, NextResponse } from "next/server";

import { backendFetch } from "@/lib/backend";

// Generic BFF proxy: /api/backend/<herhangi-bir-yol> -> FastAPI'de ayni yol.
// Panelin TUM veri cagrilari buradan gecer; cookie'deki jeton okunup backend'e
// Authorization: Bearer ile iletilir, gerekirse 401'de refresh + retry yapilir
// (bkz. lib/backend.ts, ADR-030). Tarayici backend'e dogrudan asla erismez.

async function handle(request: NextRequest, path: string[]): Promise<NextResponse> {
  const search = request.nextUrl.search; // "?...": query string oldugu gibi tasinir
  const target = `/${path.join("/")}${search}`;
  const method = request.method;
  const hasBody = method !== "GET" && method !== "HEAD";
  const body = hasBody ? await request.text() : undefined;

  const res = await backendFetch(target, {
    method,
    body,
    headers: hasBody ? { "Content-Type": "application/json" } : {},
  });

  const text = await res.text();
  return new NextResponse(text, {
    status: res.status,
    headers: { "Content-Type": res.headers.get("Content-Type") ?? "application/json" },
  });
}

type Ctx = { params: { path: string[] } };

export const GET = (req: NextRequest, ctx: Ctx) => handle(req, ctx.params.path);
export const POST = (req: NextRequest, ctx: Ctx) => handle(req, ctx.params.path);
export const PATCH = (req: NextRequest, ctx: Ctx) => handle(req, ctx.params.path);
export const PUT = (req: NextRequest, ctx: Ctx) => handle(req, ctx.params.path);
export const DELETE = (req: NextRequest, ctx: Ctx) => handle(req, ctx.params.path);
