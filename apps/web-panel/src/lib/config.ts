// SADECE sunucu tarafinda okunur (route handler'lar / server bilesenleri).
// BACKEND_URL tarayiciya asla gonderilmez.
export const BACKEND_URL = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";
export const COOKIE_SECURE = process.env.COOKIE_SECURE === "true";
