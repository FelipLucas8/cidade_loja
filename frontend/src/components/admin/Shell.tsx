"use client";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { AdminProfile } from "@/lib/types";
import { MeContext } from "@/lib/me";
import { ToastProvider } from "./Toast";

const I = ({ d }: { d: string }) => <svg viewBox="0 0 24 24" aria-hidden="true"><path d={d} /></svg>;
type NavItem = { href: string; label: string; d: string; platformOnly?: boolean; partnerOnly?: boolean };
const NAV: NavItem[] = [
  { href: "/admin", label: "Painel", d: "M3 3h7v9H3zM14 3h7v5h-7zM14 12h7v9h-7zM3 16h7v5H3z" },
  { href: "/admin/produtos", label: "Produtos", d: "M21 8 12 3 3 8v8l9 5 9-5zM3 8l9 5 9-5M12 13v8" },
  { href: "/admin/estoque", label: "Estoque e canais", d: "M4 7h16M4 12h16M4 17h10" },
  { href: "/admin/pedidos", label: "Pedidos", d: "M6 7h12l-1 13H7zM9 7a3 3 0 0 1 6 0", platformOnly: true },
  { href: "/admin/clientes", label: "Clientes", platformOnly: true, d: "M16 20v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M10 10a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM20 20v-2a4 4 0 0 0-3-3.9M15 4.1a3 3 0 0 1 0 5.8" },
  { href: "/admin/whatsapp", label: "WhatsApp", platformOnly: true, d: "M20 12a8 8 0 0 1-11.9 7L4 20l1.1-4A8 8 0 1 1 20 12zM9 8.5c0 3 2.5 5.5 5.5 5.5l1-1.3-1.7-.9-.8.6a3.4 3.4 0 0 1-1.7-1.7l.6-.8-.9-1.7z" },
  { href: "/admin/entregas", label: "Entregas", d: "M3 7h11v9H3zM14 10h4l3 3v3h-7z", platformOnly: true },
  { href: "/admin/retirar", label: "Retirar nas lojas", d: "M3 9l2-5h14l2 5M4 9v11h16V9M9 20v-6h6v6", platformOnly: true },
  { href: "/admin/parceiros", label: "Lojas parceiras", d: "M3 21V8l9-5 9 5v13M9 21v-6h6v6M3 21h18", platformOnly: true },
  { href: "/admin/extrato", label: "Extrato e notas", d: "M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6", partnerOnly: true },
  { href: "/admin/vendas", label: "Vendas", d: "M3 17l6-6 4 4 8-8M15 7h6v6" },
  { href: "/admin/relatorios", label: "Relatórios", d: "M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h7" },
  { href: "/admin/tipos", label: "Tipos de produto", d: "M4 6h16M4 12h16M4 18h10" },
  { href: "/admin/comecar", label: "Primeiros passos", d: "M5 21V4M5 4h12l-2 4 2 4H5", platformOnly: true },
  { href: "/admin/dados", label: "Dados da loja", partnerOnly: true, d: "M4 4h16v16H4zM8 9h8M8 13h8M8 17h5" },
  { href: "/admin/config", label: "Configurações", platformOnly: true, d: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM19 12l2-1-2-4-2 1-2-1-.5-2.5h-4L10 7 8 8 6 7 4 11l2 1v2l-2 1 2 4 2-1 2 1 .5 2.5h4L14 19l2-1 2 1 2-4-2-1z" },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [p, setP] = useState<AdminProfile | null>(null);
  const [ready, setReady] = useState(false);
  const [open, setOpen] = useState(0);
  const [pick, setPick] = useState(0);
  const [platform, setPlatform] = useState(true);
  const [err, setErr] = useState("");

  useEffect(() => {
    let live = true;
    api<{ platform: boolean }>("/auth/me")
      .then(async (me) => {
        const prof = await api<AdminProfile>("/admin/profile");
        let abertos = 0, retirar = 0;
        if (me.platform) {
          const [o, pk] = await Promise.all([api<{ counts: { abertos: number } }>("/admin/orders?status=abertos"), api<{ orders: number }>("/admin/pickups")]);
          abertos = o.counts.abertos; retirar = pk.orders;
        }
        if (live) { setPlatform(me.platform); setP(prof); setOpen(abertos); setPick(retirar); setReady(true); }
      })
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) router.replace("/admin/entrar");
        else setErr(e.message);
      });
    return () => { live = false; };
  }, [router, path]);

  async function logout() {
    try { await api("/auth/logout", { method: "POST" }); } catch {}
    router.replace("/admin/entrar");
  }
  if (err) return <main className="main"><div className="flash err">{err}</div></main>;
  if (!ready || !p) return <main className="main"><p className="muted">Carregando…</p></main>;
  const on = (h: string) => (h === "/admin" ? path === "/admin" : path.startsWith(h));
  return (
    <ToastProvider>
      <MeContext.Provider value={{ platform, store: p.store_name }}>
      <div className="shell" style={{ ["--accent" as string]: p.accent }}>
        <aside className="side">
          <div className="brand"><i>{p.store_name.slice(0, 1).toUpperCase()}</i>{p.store_name}</div>
          {NAV.filter((n) => (platform ? !n.partnerOnly : !n.platformOnly)).map((n) => (
            <a key={n.href} href={n.href} className={on(n.href) ? "on" : ""} onClick={(e) => { e.preventDefault(); router.push(n.href); }}>
              <I d={n.d} /><span>{n.label}</span>
              {n.href === "/admin/pedidos" && open > 0 && <em className="count">{open}</em>}
              {n.href === "/admin/retirar" && pick > 0 && <em className="count">{pick}</em>}
            </a>
          ))}
          <div className="sp" />
          {platform && <a href="/" target="_blank" rel="noopener"><I d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" /><span>Ver a loja</span></a>}
          <a href="#sair" onClick={(e) => { e.preventDefault(); logout(); }}><I d="M9 4H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h4M16 8l4 4-4 4M20 12H9" /><span>Sair</span></a>
          <div className="tiny">Estoque Dever</div>
        </aside>
        <main className="main">{children}</main>
      </div>
      </MeContext.Provider>
    </ToastProvider>
  );
}
