"use client";
import { useRef, useState } from "react";
import { api } from "@/lib/api";
import { useFetch } from "@/lib/hooks";
import type { AdminHero, AdminSlide } from "@/lib/types";
import { useAction, useToast } from "./Toast";

const MODES: { id: AdminHero["mode"]; name: string; text: string }[] = [
  { id: "text", name: "Só texto", text: "Mostra o título e o texto da vitrine com uma foto de produto ao lado. É o padrão." },
  { id: "banner", name: "Banner fixo", text: "Uma imagem sempre no topo da loja: a primeira da lista que estiver ligada." },
  { id: "carousel", name: "Carrossel automático", text: "Várias imagens que trocam sozinhas. O visitante também pode passar com as setas." },
];
const SECONDS = [3, 4, 5, 6, 8, 10, 15];

function SlideEditor({ s, index, total, hero, onChange }: { s: AdminSlide; index: number; total: number; hero: AdminHero; onChange: (h: AdminHero) => void }) {
  const act = useAction();
  const toast = useToast();
  const [d, setD] = useState({ title: s.title, subtitle: s.subtitle, button_label: s.button_label, link: s.link });
  const wide = useRef<HTMLInputElement>(null);
  const tall = useRef<HTMLInputElement>(null);
  const call = async (path: string, init: { method?: string; json?: unknown; form?: FormData }, ok?: string) => {
    let res: AdminHero | null = null;
    const done = await act(async () => { res = await api<AdminHero>(path, init); }, ok);
    if (done && res) { onChange(res); if ((res as AdminHero).note) toast((res as AdminHero).note!); }
    return done;
  };
  const save = (k: keyof typeof d) => { if (d[k] !== s[k]) call(`/admin/hero/slides/${s.id}`, { method: "PATCH", json: { [k]: d[k] } }, "Salvo."); };
  const upload = (kind: "wide" | "tall") => (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]; e.target.value = "";
    if (!file) return;
    const fd = new FormData(); fd.append("file", file);
    call(`/admin/hero/slides/${s.id}/image?kind=${kind}`, { form: fd }, kind === "wide" ? "Imagem trocada." : "Imagem do celular salva.");
  };
  const move = (by: number) => {
    const ids = hero.slides.map((x) => x.id); const j = index + by;
    [ids[index], ids[j]] = [ids[j], ids[index]];
    call("/admin/hero/slides/order", { json: { ids } });
  };
  return (
    <div className="slide-card">
      <div className="slide-media">
        <div className="slide-wide">{/* eslint-disable-next-line @next/next/no-img-element */}<img src={s.image} alt={`Imagem ${index + 1} do topo (computador)`} style={s.active ? undefined : { opacity: 0.4 }} /></div>
        <div className="slide-tall">
          {s.mobile ? <>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={s.mobile} alt="Imagem do celular" style={s.active ? undefined : { opacity: 0.4 }} /></> : <span>Sem imagem do celular</span>}
        </div>
      </div>
      <div className="slide-body">
        <div className="slide-bar">
          <b>Imagem {index + 1}</b>
          <label className="slide-on"><input type="checkbox" checked={s.active} onChange={(e) => call(`/admin/hero/slides/${s.id}`, { method: "PATCH", json: { active: e.target.checked } }, e.target.checked ? "Imagem ligada." : "Imagem desligada.")} /> Mostrar na loja</label>
          <span className="sp" />
          <button type="button" className="btn ghost small" disabled={index === 0} onClick={() => move(-1)} aria-label="Subir na ordem">↑</button>
          <button type="button" className="btn ghost small" disabled={index === total - 1} onClick={() => move(1)} aria-label="Descer na ordem">↓</button>
          <button type="button" className="btn ghost small danger" onClick={() => { if (confirm("Apagar esta imagem do topo?")) call(`/admin/hero/slides/${s.id}`, { method: "DELETE" }, "Imagem apagada."); }}>Apagar</button>
        </div>
        <div className="row">
          <div><label htmlFor={`t${s.id}`}>Título sobre a imagem (opcional)</label><input id={`t${s.id}`} maxLength={60} value={d.title} onChange={(e) => setD({ ...d, title: e.target.value })} onBlur={() => save("title")} /></div>
          <div><label htmlFor={`s${s.id}`}>Texto menor (opcional)</label><input id={`s${s.id}`} maxLength={160} value={d.subtitle} onChange={(e) => setD({ ...d, subtitle: e.target.value })} onBlur={() => save("subtitle")} /></div>
        </div>
        <div className="row">
          <div><label htmlFor={`b${s.id}`}>Texto do botão (opcional)</label><input id={`b${s.id}`} maxLength={30} placeholder="Ver coleção" value={d.button_label} onChange={(e) => setD({ ...d, button_label: e.target.value })} onBlur={() => save("button_label")} /></div>
          <div><label htmlFor={`l${s.id}`}>Para onde leva ao clicar</label><input id={`l${s.id}`} maxLength={200} placeholder="#produtos ou https://..." value={d.link} onChange={(e) => setD({ ...d, link: e.target.value })} onBlur={() => save("link")} /></div>
        </div>
        <p className="slide-actions">
          <input ref={wide} type="file" accept="image/*" hidden onChange={upload("wide")} />
          <input ref={tall} type="file" accept="image/*" hidden onChange={upload("tall")} />
          <button type="button" className="btn ghost small" onClick={() => wide.current?.click()}>Trocar imagem</button>
          <button type="button" className="btn ghost small" onClick={() => tall.current?.click()}>{s.mobile ? "Trocar imagem do celular" : "Enviar imagem do celular"}</button>
          {s.mobile && <button type="button" className="btn ghost small" onClick={() => call(`/admin/hero/slides/${s.id}/mobile`, { method: "DELETE" }, "Imagem do celular removida.")}>Remover imagem do celular</button>}
        </p>
      </div>
    </div>
  );
}

export function HeroSettings() {
  const h = useFetch<AdminHero>("/admin/hero");
  const act = useAction();
  const toast = useToast();
  const add = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const data = h.data;
  if (!data) return <div className="card"><h2>Topo da loja</h2><p className="muted">{h.error || "Carregando..."}</p></div>;
  const set = (v: AdminHero) => h.setData(v);
  const setMode = async (mode: AdminHero["mode"]) => {
    if (await act(() => api("/admin/profile", { method: "PUT", json: { hero_mode: mode } }), "Topo da loja atualizado.")) set({ ...data, mode });
  };
  const setInterval_ = async (interval: number) => {
    if (await act(() => api("/admin/profile", { method: "PUT", json: { hero_interval: interval } }), "Tempo atualizado.")) set({ ...data, interval });
  };
  const upload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files ?? []); e.target.value = "";
    if (!files.length) return;
    setBusy(true);
    let cur = data;
    for (const file of files.slice(0, data.max_slides - data.slides.length)) {
      const fd = new FormData(); fd.append("file", file);
      let res: AdminHero | null = null;
      if (!(await act(async () => { res = await api<AdminHero>("/admin/hero/slides", { form: fd }); }))) break;
      cur = res!; if (cur.note) toast(cur.note);
    }
    set(cur);
    setBusy(false);
    if (cur.mode === "text" && cur.slides.length) toast("Imagem enviada. Para ela aparecer na loja, escolha Banner fixo ou Carrossel acima.");
  };
  const full = data.slides.length >= data.max_slides;
  return (
    <div className="card" id="topo-da-loja">
      <h2>Topo da loja</h2>
      <p className="muted small">A primeira coisa que o cliente vê. As mudanças deste quadro valem na hora, sem precisar do botão Salvar lá embaixo.</p>
      <div className="modes" role="radiogroup" aria-label="Como o topo aparece">
        {MODES.map((m) => (
          <label key={m.id} className={`mode${data.mode === m.id ? " on" : ""}`}>
            <input type="radio" name="hero_mode" checked={data.mode === m.id} onChange={() => setMode(m.id)} />
            <b>{m.name}</b><span>{m.text}</span>
          </label>
        ))}
      </div>
      {data.mode === "carousel" && (
        <div className="row" style={{ marginTop: 6 }}>
          <div style={{ maxWidth: 260 }}><label htmlFor="hi">Tempo de cada imagem</label>
            <select id="hi" value={data.interval} onChange={(e) => setInterval_(Number(e.target.value))}>{SECONDS.map((s) => <option key={s} value={s}>{s} segundos</option>)}</select></div>
        </div>
      )}
      {data.mode === "text" && data.slides.length > 0 && <p className="banner" style={{ marginTop: 12 }}><span>As imagens abaixo estão guardadas, mas só aparecem na loja com Banner fixo ou Carrossel.</span></p>}
      {data.mode === "carousel" && data.slides.filter((s) => s.active).length < 2 && <p className="banner" style={{ marginTop: 12 }}><span>{data.slides.some((s) => s.active) ? "Só há uma imagem ligada, então a loja mostra como banner fixo." : "Nenhuma imagem ligada: a loja mostra o topo só com texto."} Adicione mais imagens para o carrossel girar.</span></p>}
      {data.mode === "banner" && data.slides.filter((s) => s.active).length === 0 && <p className="banner" style={{ marginTop: 12 }}><span>Nenhuma imagem ligada: a loja mostra o topo só com texto.</span></p>}

      <h3 style={{ marginTop: 18 }}>Imagens ({data.slides.length} de {data.max_slides})</h3>
      <p className="muted small">Tamanho ideal para computador: {data.wide[0]} × {data.wide[1]} pixels (formato largo). Para celular, uma imagem vertical de {data.tall[0]} × {data.tall[1]} pixels; sem ela, o centro da imagem larga é usado. Se enviar a imagem do celular, envie para todas as imagens, assim a loja usa o formato vertical no celular. Deixe o texto longe das bordas e evite letras escritas dentro da foto, porque as bordas podem ser cortadas em telas diferentes.</p>
      {data.slides.map((s, i) => <SlideEditor key={s.id} s={s} index={i} total={data.slides.length} hero={data} onChange={set} />)}
      <p>
        <input ref={add} type="file" accept="image/*" multiple hidden onChange={upload} />
        <button type="button" className={`btn${busy ? " is-busy" : ""}`} disabled={full || busy} onClick={() => add.current?.click()}>{full ? "Limite de imagens atingido" : "Adicionar imagens"}</button>{" "}
        <a className="btn ghost" href="/" target="_blank" rel="noopener">Ver a loja</a>
      </p>
    </div>
  );
}
