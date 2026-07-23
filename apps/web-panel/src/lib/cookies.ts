import { COOKIE_SECURE } from "./config";

// JWT'ler yalniz httpOnly cookie olarak tutulur — tarayici JS'i bunlara ASLA
// erisemez (XSS'e karsi savunma, bkz. docs/architecture-decisions.md ADR-030).
export const ACCESS_COOKIE = "sb_access";
export const REFRESH_COOKIE = "sb_refresh";
// Rol adı (JWT DEĞİL, hassas değil) — yalnız middleware'in rol-bazlı UX
// yönlendirmesi için (Faz 20). Güvenlik kararı buna dayanmaz.
export const ROLE_COOKIE = "sb_role";

// Faz 7 token omurleri: access 15dk, refresh 7 gun.
export const ACCESS_MAX_AGE = 15 * 60;
export const REFRESH_MAX_AGE = 7 * 24 * 60 * 60;

type CookieOptions = {
  httpOnly: true;
  secure: boolean;
  sameSite: "lax";
  path: string;
  maxAge: number;
};

function baseOptions(maxAge: number): CookieOptions {
  return {
    httpOnly: true,
    secure: COOKIE_SECURE,
    sameSite: "lax",
    path: "/",
    maxAge,
  };
}

export const accessCookieOptions = () => baseOptions(ACCESS_MAX_AGE);
export const refreshCookieOptions = () => baseOptions(REFRESH_MAX_AGE);
// sb_role da httpOnly — yalnız middleware (sunucu) okur; istemci rolü login
// yanıtından alır. Refresh ile aynı ömür.
export const roleCookieOptions = () => baseOptions(REFRESH_MAX_AGE);
