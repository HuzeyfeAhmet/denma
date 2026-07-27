import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { BACKEND_URL } from "@/lib/config";
import {
  ACCESS_COOKIE,
  REFRESH_COOKIE,
  ROLE_COOKIE,
  accessCookieOptions,
  refreshCookieOptions,
  roleCookieOptions,
} from "@/lib/cookies";

// POST /api/auth/register — firma kaydı (Faz 19.5). Backend POST
// /auth/register-company'e sunucu-sunucu istek atar; register zaten token
// döndürdüğü için kullanıcı otomatik giriş yapmış olur (cookie'ler yazılır,
// login ile aynı BFF deseni). Kaydı yapan her zaman firma_admini olur.
export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  if (!body) return NextResponse.json({ error: "invalid_request" }, { status: 400 });

  const res = await fetch(`${BACKEND_URL}/auth/register-company`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });

  const text = await res.text();
  if (!res.ok) {
    // Doğrulama/çakışma hatalarını (422/409) istemciye geçir (mesajı göster).
    return new NextResponse(text, {
      status: res.status,
      headers: { "Content-Type": "application/json" },
    });
  }

  const data = JSON.parse(text) as { access_token: string; refresh_token: string };
  const store = cookies();
  store.set(ACCESS_COOKIE, data.access_token, accessCookieOptions());
  store.set(REFRESH_COOKIE, data.refresh_token, refreshCookieOptions());
  // Firma kaydını yapan kullanıcı daima firma_admini'dir.
  store.set(ROLE_COOKIE, "firma_admini", roleCookieOptions());

  return NextResponse.json({ ok: true, role: "firma_admini" });
}
