import "server-only";

/** Chamada feita pelo servidor do Next (páginas da loja), direto na API. */
const API_URL = process.env.API_URL || "http://127.0.0.1:8000";

export class ServerApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function serverApi<T>(path: string): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}/api/v1${path}`, { cache: "no-store" });
  } catch {
    throw new ServerApiError("A loja está fora do ar por um instante. Tente de novo em alguns minutos.", 503);
  }
  if (!res.ok) {
    let msg = "Não foi possível carregar a página.";
    try {
      msg = (await res.json()).detail ?? msg;
    } catch {}
    throw new ServerApiError(msg, res.status);
  }
  return res.json() as Promise<T>;
}
