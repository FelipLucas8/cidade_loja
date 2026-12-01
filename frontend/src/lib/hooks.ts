"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "./api";

/** Busca dados da API e permite recarregar. Redireciona para o login se a sessão acabou. */
export function useFetch<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const seq = useRef(0);
  const load = useCallback(async () => {
    if (!path) return;
    const my = ++seq.current;
    try {
      const d = await api<T>(path);
      if (my === seq.current) { setData(d); setError(""); }
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) { window.location.href = "/admin/entrar"; return; }
      if (my === seq.current) setError((e as Error).message);
    }
    if (my === seq.current) setLoading(false);
  }, [path]);
  useEffect(() => { setLoading(true); load(); }, [load]);
  return { data, error, loading, reload: load, setData };
}

export const fileUrl = (path: string) => path;
