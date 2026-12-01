/** Conversa com a API. No navegador usa o mesmo endereço do site (o Next repassa /api para a API). */

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

const PREFIX = "/api/v1";

async function parse<T>(res: Response): Promise<T> {
  if (res.status === 204) return undefined as T;
  const ct = res.headers.get("content-type") || "";
  const body = ct.includes("json") ? await res.json() : await res.text();
  if (!res.ok) {
    const msg = typeof body === "object" && body && "detail" in body ? String((body as { detail: unknown }).detail) : "Algo deu errado. Tente de novo.";
    throw new ApiError(msg, res.status);
  }
  return body as T;
}

/** Chamada feita pelo navegador. */
export async function api<T>(path: string, opts: { method?: string; json?: unknown; form?: FormData } = {}): Promise<T> {
  const init: RequestInit = { method: opts.method ?? (opts.json || opts.form ? "POST" : "GET"), credentials: "same-origin", cache: "no-store" };
  if (opts.json !== undefined) {
    init.body = JSON.stringify(opts.json);
    init.headers = { "Content-Type": "application/json" };
  } else if (opts.form) init.body = opts.form;
  let res: Response;
  try {
    res = await fetch(PREFIX + path, init);
  } catch {
    throw new ApiError("Não consegui falar com o servidor. Confira sua internet e tente de novo.", 0);
  }
  return parse<T>(res);
}
