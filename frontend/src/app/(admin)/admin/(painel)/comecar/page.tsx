"use client";
import { useFetch } from "@/lib/hooks";
import { Head, Loading } from "@/components/admin/ui";

interface Check { done: number; total: number; steps: { title: string; done: boolean; link: string; hint: string }[] }

export default function Comecar() {
  const c = useFetch<Check>("/admin/checklist");
  if (!c.data) return <Loading error={c.error} loading={c.loading} />;
  const x = c.data;
  return (
    <>
      <Head title="Primeiros passos" sub={`${x.done} de ${x.total} feitos. Cada item se marca sozinho quando você faz.`} />
      <div className="card">
        <div className="progress"><i style={{ width: `${Math.round((x.done / x.total) * 100)}%` }} /></div>
        <ul className="steps">
          {x.steps.map((s) => (
            <li key={s.title} className={s.done ? "done" : ""}>
              <span className="dot">{s.done ? "✓" : ""}</span>
              <div style={{ flex: 1 }}><b>{s.title}</b><div className="muted small">{s.hint}</div></div>
              {!s.done && <a className="btn ghost small" href={s.link}>Abrir</a>}
            </li>
          ))}
        </ul>
      </div>
      <div className="card"><h2>Depois disso</h2>
        <ul className="list">
          <li><span><b>Colocar a loja na internet</b><br /><span className="muted small">Veja o passo a passo em <code>docs/04-publicar-no-azure.md</code>.</span></span></li>
          <li><span><b>Pagamento automático no site</b><br /><span className="muted small">Hoje o Pix é conferido por você. O pagamento automático exige CNPJ e conta em um provedor (veja <code>docs/07-proximos-passos.md</code>).</span></span></li>
          <li><span><b>Mais lojas no mesmo sistema</b><br /><span className="muted small">O banco já foi desenhado para várias lojas. A tela para cadastrá-las vem depois.</span></span></li>
        </ul>
      </div>
    </>
  );
}
