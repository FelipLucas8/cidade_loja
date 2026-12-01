"use client";
import { createContext, useCallback, useContext, useState } from "react";

type Toast = { text: string; error?: boolean } | null;
const Ctx = createContext<(text: string, error?: boolean) => void>(() => {});
export const useToast = () => useContext(Ctx);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [t, setT] = useState<Toast>(null);
  const show = useCallback((text: string, error = false) => {
    setT({ text, error });
    setTimeout(() => setT((x) => (x && x.text === text ? null : x)), error ? 7000 : 3500);
  }, []);
  return (
    <Ctx.Provider value={show}>
      {t && <div className={`flash ${t.error ? "err" : ""}`} role={t.error ? "alert" : "status"} style={{ position: "fixed", top: 12, right: 12, zIndex: 50, maxWidth: 420, boxShadow: "0 6px 24px #0003" }}>{t.text}</div>}
      {children}
    </Ctx.Provider>
  );
}

/** Roda uma ação, mostra erro em aviso e devolve true se deu certo. */
export function useAction() {
  const toast = useToast();
  return useCallback(async (fn: () => Promise<unknown>, ok?: string) => {
    try { await fn(); if (ok) toast(ok); return true; } catch (e) { toast((e as Error).message, true); return false; }
  }, [toast]);
}
