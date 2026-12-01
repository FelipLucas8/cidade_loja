/** Formatação para pessoas: dinheiro, telefone, datas no horário de Brasília. */

export function brl(cents: number | null | undefined): string {
  const c = Math.round(cents ?? 0);
  const sign = c < 0 ? "-" : "";
  const abs = Math.abs(c);
  const reais = Math.floor(abs / 100).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `${sign}R$ ${reais},${String(abs % 100).padStart(2, "0")}`;
}

/** Valor para dentro de um campo de texto: 12990 -> "129,90" (vazio se for zero e `blankZero`). */
export function moneyField(cents: number | null | undefined, blankZero = false): string {
  const c = cents ?? 0;
  if (!c && blankZero) return "";
  return `${Math.floor(c / 100).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".")},${String(c % 100).padStart(2, "0")}`;
}

/** "1.299,90" -> 129990 */
export function parseMoney(text: string): number {
  const d = text.replace(/\D/g, "");
  return d ? parseInt(d, 10) : 0;
}

export function phoneFmt(raw: string | null | undefined): string {
  let d = (raw ?? "").replace(/\D/g, "");
  if (d.startsWith("55") && d.length > 11) d = d.slice(2);
  if (d.length === 11) return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`;
  if (d.length === 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`;
  return raw ?? "";
}

const TZ = "America/Sao_Paulo";

/** "25/11 14:30" */
export function dt(iso: string | null | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  const p = new Intl.DateTimeFormat("pt-BR", { timeZone: TZ, day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false }).formatToParts(d);
  const g = (t: string) => p.find((x) => x.type === t)?.value ?? "";
  return `${g("day")}/${g("month")} ${g("hour")}:${g("minute")}`;
}

export function cap(text: string): string {
  return text ? text.charAt(0).toUpperCase() + text.slice(1) : text;
}

export function docLabel(kind: string): string {
  return kind === "CNPJ" ? "CNPJ" : "CPF";
}
