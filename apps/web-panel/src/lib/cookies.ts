import { COOKIE_SECURE } from "./config";

// JWT'ler yalniz httpOnly cookie olarak tutulur — tarayici JS'i bunlara ASLA
// erisemez (XSS'e karsi savunma, bkz. docs/architecture-decisions.md ADR-030).
export const ACCESS_COOKIE = "sb_access";
export const REFRESH_COOKIE = "sb_refresh";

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
