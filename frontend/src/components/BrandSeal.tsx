/** Selo da marca: anel fino, as iniciais da loja em serifa e um traço azul-claro.
 *  Usa as iniciais do nome da loja (Cidade Loja → CL), então muda junto com o nome em Configurações. */
export function initials(name: string): string {
  const words = name.trim().split(/\s+/).filter(Boolean);
  const pick = words.length > 1 ? words.slice(0, 2).map((w) => w[0]).join("") : (words[0] ?? "L").slice(0, 2);
  return pick.toUpperCase();
}

export function BrandSeal({ name, className = "seal" }: { name: string; className?: string }) {
  return (
    <svg className={className} viewBox="0 0 100 100" role="img" aria-label={`Selo ${name}`}>
      <circle cx="50" cy="50" r="44" fill="none" stroke="currentColor" strokeWidth="3" />
      <text x="50" y="62" textAnchor="middle" fontFamily='"Instrument Serif", "Times New Roman", serif' fontSize="44" fill="currentColor">{initials(name)}</text>
      <path d="M36 72H64" stroke="#5AA9E6" strokeWidth="3.4" strokeLinecap="round" />
    </svg>
  );
}
