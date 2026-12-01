"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

export default function Entrar() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  async function go(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setErr("");
    try { await api("/auth/login", { json: { email, password } }); router.replace("/admin"); }
    catch (ex) { setErr((ex as Error).message); setBusy(false); }
  }
  return (
    <main className="wrap login">
      <h1>Painel da loja</h1>
      <p className="muted">Entre para cuidar do estoque e dos pedidos.</p>
      {err && <div className="flash err" role="alert">{err}</div>}
      <form className="card" onSubmit={go}>
        <label htmlFor="email">E-mail</label>
        <input id="email" type="email" autoComplete="username" autoFocus required value={email} onChange={(e) => setEmail(e.target.value)} />
        <label htmlFor="senha">Senha</label>
        <input id="senha" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        <p><button className={`btn${busy ? " is-busy" : ""}`} type="submit">Entrar</button></p>
      </form>
    </main>
  );
}
