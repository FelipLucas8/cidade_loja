import { brl } from "@/lib/format";

/** Preço de venda e, quando há desconto, o preço original riscado (e a porcentagem, se pedida). */
export function Price({ cents, was, pct, showPct = false }: { cents: number; was?: number | null; pct?: number; showPct?: boolean }) {
  if (!was || was <= cents) return <span className="pr">{brl(cents)}</span>;
  return (
    <span className="pr sale">
      <span className="sr">De </span><s className="was">{brl(was)}</s><span className="sr"> por </span><b>{brl(cents)}</b>
      {showPct && !!pct && <span className="off" aria-label={`${pct}% de desconto`}>-{pct}%</span>}
    </span>
  );
}
