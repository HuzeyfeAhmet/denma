import type { ApiError } from "@su-tup-bayii/shared-types";

// İstemci tarafı BFF proxy yardımcısı (Faz 19.5). Tüm panel sayfaları backend'e
// bu helper üzerinden, /api/backend/* proxy'siyle (Faz 15) erişir. Hata
// durumunda backend'in standart {error:{message}} zarfından okunabilir bir
// mesajla ApiRequestError fırlatır.
export class ApiRequestError extends Error {
  status: number;
  code: string | null;

  constructor(message: string, status: number, code: string | null) {
    super(message);
    this.name = "ApiRequestError";
    this.status = status;
    this.code = code;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api/backend${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });

  if (res.status === 204) return undefined as T;

  const text = await res.text();
  const data = text ? JSON.parse(text) : null;

  if (!res.ok) {
    const err = data as ApiError | null;
    const message = err?.error?.message ?? "Bir hata oluştu.";
    throw new ApiRequestError(message, res.status, err?.error?.code ?? null);
  }
  return data as T;
}

export const apiGet = <T>(path: string): Promise<T> => request<T>(path);

export const apiPost = <T>(path: string, body?: unknown): Promise<T> =>
  request<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });

export const apiPatch = <T>(path: string, body?: unknown): Promise<T> =>
  request<T>(path, { method: "PATCH", body: body === undefined ? undefined : JSON.stringify(body) });
