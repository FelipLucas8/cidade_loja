"use client";
import { useFetch } from "@/lib/hooks";
import { Head, Loading } from "@/components/admin/ui";
import { StatementView, type Statement } from "@/components/admin/Statement";

export default function Extrato() {
  const r = useFetch<Statement>("/admin/statement");
  if (!r.data) return <Loading error={r.error} loading={r.loading} />;
  return (
    <>
      <Head title="Extrato e notas fiscais" sub="O que a Cidade Loja vendeu das suas peças, a comissão e quanto você recebe." />
      <StatementView s={r.data} reload={r.reload} />
    </>
  );
}
