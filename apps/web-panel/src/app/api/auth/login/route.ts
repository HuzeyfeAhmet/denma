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

// POST /api/auth/login
// Backend'e (POST /auth/login) sunucu-sunucu istek atar, donen access/refresh
// jetonlarini httpOnly cookie olarak yazar. Jetonlar yanit govdesinde tarayiciya
// DONMEZ — amac tam olarak budur (bkz. ADR-030).
export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  if (!body || typeof body.email !== "string" || typeof body.password !== "string") {
    return NextResponse.json({ error: "invalid_request" }, { status: 400 });
  }

  const res = await fetch(`${BACKEND_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      company_slug: body.company_slug || null,
      email: body.email,
      password: body.password,
    }),
    cache: "no-store",
  });

  if (!res.ok) {
    // Generic hata — backend'in user-enumeration korumasini frontend'de de
    // bozma (Faz 7): "kullanici yok" ile "sifre yanlis" ayirt edilmez.
    return NextResponse.json({ error: "invalid_credentials" }, { status: 401 });
  }

  const data = (await res.json()) as { access_token: string; refresh_token: string };
  const store = cookies();
  store.set(ACCESS_COOKIE, data.access_token, accessCookieOptions());
  store.set(REFRESH_COOKIE, data.refresh_token, refreshCookieOptions());

  // Rolü backend'den al (sunucu-sunucu) — sb_role cookie'sine yaz (middleware'in
  // rol-bazlı yönlendirmesi için, UX) ve yanıtta döndür (istemci login sonrası
  // doğru ekrana yönlensin). Rol adı hassas değildir; JWT tarayıcıya sızmaz.
  let role: string | null = null;
  const meRes = await fetch(`${BACKEND_URL}/users/me`, {
    headers: { Authorization: `Bearer ${data.access_token}` },
    cache: "no-store",
  });
  if (meRes.ok) {
    role = ((await meRes.json()) as { role: string | null }).role ?? null;
    if (role) store.set(ROLE_COOKIE, role, roleCookieOptions());
  }

  return NextResponse.json({ ok: true, role });
}
