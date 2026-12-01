"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";

const KEY = "dever_aviso_loja";
const DAYS = 7;

const hash = (t: string) => { let h = 0; for (let i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) | 0; return String(h); };
const seen = (t: string) => {
  try { const v = JSON.parse(localStorage.getItem(KEY) || "null"); return !!v && v.h === hash(t) && Date.now() - v.at < DAYS * 864e5; } catch { return false; }
};
const remember = (t: string) => { try { localStorage.setItem(KEY, JSON.stringify({ h: hash(t), at: Date.now() })); } catch { /* sem armazenamento: avisa de novo na próxima visita */ } };

/** Aviso pequeno ao entrar na loja (ex.: prazo de entrega). Aparece uma vez por semana para cada pessoa e só na vitrine e nas páginas de produto. */
export function StoreNotice({ text, storeName }: { text: string; storeName: string }) {
  const path = usePathname();
  const eligible = path === "/" || path.startsWith("/p/");
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const ok = useRef<HTMLButtonElement>(null);
  const x = useRef<HTMLButtonElement>(null);
  const from = useRef<Element | null>(null);

  useEffect(() => {
    if (!eligible || !text || seen(text)) return;
    const t = setTimeout(() => { from.current = document.activeElement; setOpen(true); }, 900);
    return () => clearTimeout(t);
  }, [eligible, text]);

  const close = () => { remember(text); setOpen(false); (from.current as HTMLElement | null)?.focus?.(); };

  useEffect(() => {
    if (!open) return;
    box.current?.focus();
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") { e.preventDefault(); close(); }
      if (e.key === "Tab") { // o foco fica dentro do aviso
        const first = x.current, last = ok.current;
        const at = document.activeElement;
        if (e.shiftKey && (at === first || at === box.current)) { e.preventDefault(); last?.focus(); }
        else if (!e.shiftKey && at === last) { e.preventDefault(); first?.focus(); }
      }
    };
    document.addEventListener("keydown", key);
    return () => { document.removeEventListener("keydown", key); document.body.style.overflow = prev; };
  }, [open]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!open || !eligible) return null;
  return (
    <div className="aviso-back" onClick={(e) => { if (e.target === e.currentTarget) close(); }}>
      <div className="aviso" ref={box} tabIndex={-1} role="dialog" aria-modal="true" aria-labelledby="aviso-t" aria-describedby="aviso-l">
        <div className="aviso-top">
          <span className="aviso-brand">{storeName}</span>
          <button ref={x} type="button" className="aviso-x" aria-label="Fechar aviso" onClick={close}>
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" /></svg>
          </button>
        </div>
        <svg className="aviso-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h11v9H3zM14 10h4l3 3v3h-7" /><circle cx="7.5" cy="17.5" r="1.6" /><circle cx="17" cy="17.5" r="1.6" /></svg>
        <h2 id="aviso-t" className={text.length > 90 ? "long" : undefined}>{text.split(" ").map((w, i) => <span key={i}>{i ? " " : ""}{w.includes("-") ? <span style={{ whiteSpace: "nowrap" }}>{w}</span> : w}</span>)}</h2>
        <ul id="aviso-l" className="aviso-list">
          <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 21 12 12 21 3 12z" /><path d="m9 12 3 3 3-3" /></svg>Pix com QR Code, sem cadastro</li>
          <li><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg>Acompanhe cada etapa pelo WhatsApp</li>
          <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12a8 8 0 1 0 3-6.2" /><path d="M4 4v4h4" /></svg>Devolução em até 7 dias</li>
        </ul>
        <button ref={ok} type="button" className="aviso-ok" onClick={close}>Continuar comprando</button>
      </div>
    </div>
  );
}
