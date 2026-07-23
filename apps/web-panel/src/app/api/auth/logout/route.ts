import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { ACCESS_COOKIE, REFRESH_COOKIE, ROLE_COOKIE } from "@/lib/cookies";

// POST /api/auth/logout
// Refresh jetonlari stateless oldugu icin (Faz 7, ADR-019) sunucu tarafinda
// "iptal" yoktur — cikis, httpOnly cookie'leri silmekle yapilir.
export async function POST() {
  const store = cookies();
  store.delete(ACCESS_COOKIE);
  store.delete(REFRESH_COOKIE);
  store.delete(ROLE_COOKIE);
  return NextResponse.json({ ok: true });
}
