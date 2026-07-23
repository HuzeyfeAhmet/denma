import { NextRequest, NextResponse } from "next/server";

import { ACCESS_COOKIE, REFRESH_COOKIE } from "@/lib/cookies";

// UYARI: Bu middleware SADECE kullanici deneyimi icindir (oturumu olmayan
// birini /login'e yonlendirmek). GERCEK yetkilendirme DEGILDIR — o her zaman
// backend'de (require_permission, Faz 8) uygulanir. Buradaki cookie varlik
// kontrolu, jetonun gecerliligini DOGRULAMAZ; sadece "hic oturum yok"
// halini yakalar (bkz. docs/frontend-architecture.md).
export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const hasSession =
    request.cookies.has(ACCESS_COOKIE) || request.cookies.has(REFRESH_COOKIE);

  if (!hasSession && pathname !== "/login") {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    return NextResponse.redirect(url);
  }

  if (hasSession && pathname === "/login") {
    const url = request.nextUrl.clone();
    url.pathname = "/orders";
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  // /api (BFF route'lari kendi 401'ini doner), _next statik varliklar ve
  // favicon haric her sayfa icin calisir.
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"],
};
