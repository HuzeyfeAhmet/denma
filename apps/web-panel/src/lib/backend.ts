import { cookies } from "next/headers";

import { BACKEND_URL } from "./config";
import {
  ACCESS_COOKIE,
  REFRESH_COOKIE,
  accessCookieOptions,
  refreshCookieOptions,
} from "./cookies";

// Bu modul SADECE route handler'lardan cagrilir — cookie yazma (refresh
// sirasinda) yalniz orada mumkundur (Next.js: cookie mutasyonu yalniz Route
// Handler / Server Action icinde). Erisim jetonu cookie'den okunur, backend'e
// Authorization: Bearer ile sunucu-sunucu iletilir; tarayiciya jeton hic
// gorunmez (BFF deseni, bkz. docs/architecture-decisions.md ADR-030).

async function refreshTokens(): Promise<string | null> {
  const store = cookies();
  const refresh = store.get(REFRESH_COOKIE)?.value;
  if (!refresh) return null;

  const res = await fetch(`${BACKEND_URL}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refresh }),
    cache: "no-store",
  });
  if (!res.ok) return null;

  const data = (await res.json()) as { access_token: string; refresh_token: string };
  store.set(ACCESS_COOKIE, data.access_token, accessCookieOptions());
  store.set(REFRESH_COOKIE, data.refresh_token, refreshCookieOptions());
  return data.access_token;
}

export async function backendFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const store = cookies();
  let access = store.get(ACCESS_COOKIE)?.value ?? null;

  // Erisim cookie'si suresi dolup silinmisse, once refresh ile yenilemeyi dene.
  if (!access) {
    access = await refreshTokens();
    if (!access) return new Response(JSON.stringify({ error: "unauthorized" }), { status: 401 });
  }

  const doFetch = (token: string) =>
    fetch(`${BACKEND_URL}${path}`, {
      ...init,
      headers: { ...(init.headers ?? {}), Authorization: `Bearer ${token}` },
      cache: "no-store",
    });

  let res = await doFetch(access);

  // Erisim jetonu backend tarafindan reddedildiyse (401) bir kez refresh + retry.
  if (res.status === 401) {
    const newAccess = await refreshTokens();
    if (!newAccess) return res;
    res = await doFetch(newAccess);
  }

  return res;
}
