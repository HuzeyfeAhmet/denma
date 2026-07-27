import { NextRequest, NextResponse } from "next/server";

import { ACCESS_COOKIE, REFRESH_COOKIE, ROLE_COOKIE } from "@/lib/cookies";

// UYARI: Bu middleware SADECE kullanici deneyimi icindir (oturumu olmayan
// birini /login'e, teslimatciyi mobil ekrana yonlendirmek). GERCEK
// yetkilendirme DEGILDIR — o her zaman backend'de (require_permission, Faz 8;
// teslimatci sahiplik kisiti, Faz 19). Buradaki cookie'ler jetonun/rolun
// gecerliligini DOGRULAMAZ (bkz. docs/mobile-delivery-screen.md).

const DRIVER_HOME = "/my-deliveries";
const ADMIN_HOME = "/orders";

function homeFor(role: string | null): string {
  return role === "teslimatci" ? DRIVER_HOME : ADMIN_HOME;
}

// Oturum gerektirmeyen sayfalar (UX yönlendirmesi için).
const PUBLIC_PATHS = new Set(["/login", "/register"]);

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const hasSession =
    request.cookies.has(ACCESS_COOKIE) || request.cookies.has(REFRESH_COOKIE);
  const role = request.cookies.get(ROLE_COOKIE)?.value ?? null;

  if (!hasSession && !PUBLIC_PATHS.has(pathname)) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    return NextResponse.redirect(url);
  }

  if (hasSession && PUBLIC_PATHS.has(pathname)) {
    const url = request.nextUrl.clone();
    url.pathname = homeFor(role);
    return NextResponse.redirect(url);
  }

  if (hasSession) {
    const inDriverArea = pathname.startsWith(DRIVER_HOME);
    if (role === "teslimatci" && !inDriverArea) {
      // Teslimatci admin rotalarina (orders/dashboard/...) gitmeye calisirsa
      // sade mobil ekrana geri yonlendirilir.
      const url = request.nextUrl.clone();
      url.pathname = DRIVER_HOME;
      return NextResponse.redirect(url);
    }
    if (role && role !== "teslimatci" && inDriverArea) {
      // Admin/operator teslimatci ekranina gitmeye calisirsa panele donar.
      const url = request.nextUrl.clone();
      url.pathname = ADMIN_HOME;
      return NextResponse.redirect(url);
    }
  }

  return NextResponse.next();
}

export const config = {
  // /api (BFF route'lari kendi 401'ini doner), _next statik varliklar ve
  // favicon haric her sayfa icin calisir.
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"],
};
