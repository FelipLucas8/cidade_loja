"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useFetch } from "@/lib/hooks";
import { useAction } from "./Toast";

interface Item { question: string; answer: string; active: boolean }

/** Editor das perguntas frequentes da loja (página /perguntas-frequentes). */
export function FaqSettings() {
  const r = useFetch<{ items: Item[]; suggested: boolean }>("/admin/faq");
  const act = useAction();
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (r.data) setItems(r.data.items); }, [r.data]);
  if (!r.data) return null;
  const set = (i: number, k: keyof Item, v: string | boolean) => setItems((a) => a.map((x, n) => (n === i ? { ...x, [k]: v } : x)));
  const move = (i: number, d: number) => setItems((a) => { const b = [...a]; const j = i + d; if (j < 0 || j >= b.length) return a; [b[i], b[j]] = [b[j], b[i]]; return b; });
  async function save() {
    setBusy(true);
    if (await act(() => api("/admin/faq", { method: "PUT", json: { items } }), "Perguntas salvas.")) r.reload();
    setBusy(false);
  }
  return (
    <div className="card" id="faq">
      <h2>Perguntas frequentes</h2>
      <p className="muted small" style={{ marginTop: 0 }}>
        {r.data.suggested ? "Estas perguntas foram sugeridas com os dados da sua loja e já aparecem para os clientes. Edite o que quiser e salve: depois de salvar, valem só as suas." : "Estas são as perguntas que os clientes veem na página de perguntas frequentes."}{" "}
        <a href="/perguntas-frequentes" target="_blank" rel="noopener" style={{ textDecoration: "underline" }}>Ver a página</a>
      </p>
      {items.map((it, i) => (
        <div key={i} style={{ borderTop: "1px solid var(--line)", paddingTop: 10, marginTop: 10, opacity: it.active ? 1 : 0.6 }}>
          <label htmlFor={`fq${i}`}>Pergunta {i + 1}</label>
          <input id={`fq${i}`} maxLength={160} value={it.question} onChange={(e) => set(i, "question", e.target.value)} />
          <label htmlFor={`fa${i}`}>Resposta</label>
          <textarea id={`fa${i}`} rows={3} maxLength={1200} value={it.answer} onChange={(e) => set(i, "answer", e.target.value)} />
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", marginTop: 6 }}>
            <label style={{ display: "flex", gap: 6, alignItems: "center", margin: 0 }}><input type="checkbox" style={{ width: "auto" }} checked={it.active} onChange={(e) => set(i, "active", e.target.checked)} />Mostrar na loja</label>
            <button type="button" className="btn ghost small" onClick={() => move(i, -1)} disabled={i === 0} aria-label="Subir pergunta">Subir</button>
            <button type="button" className="btn ghost small" onClick={() => move(i, 1)} disabled={i === items.length - 1} aria-label="Descer pergunta">Descer</button>
            <button type="button" className="btn ghost small danger" onClick={() => setItems((a) => a.filter((_, n) => n !== i))}>Apagar</button>
          </div>
        </div>
      ))}
      <div style={{ display: "flex", gap: 8, marginTop: 14, flexWrap: "wrap" }}>
        <button type="button" className="btn ghost" onClick={() => setItems((a) => [...a, { question: "", answer: "", active: true }])} disabled={items.length >= 30}>Adicionar pergunta</button>
        <button type="button" className={`btn${busy ? " is-busy" : ""}`} onClick={save}>Salvar perguntas</button>
      </div>
    </div>
  );
}
