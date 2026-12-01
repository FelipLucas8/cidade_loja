export function Steps({ at }: { at: 1 | 2 | 3 | 4 }) {
  const names = ["Sacola", "Seus dados", "Pagamento", "Acompanhar"];
  return (
    <ol className="steps" aria-label="Etapas da compra">
      {names.map((n, i) => {
        const k = i + 1;
        const cls = k < at ? "done" : k === at ? "on" : "";
        return (
          <li key={n} className={cls} aria-current={k === at ? "step" : undefined}>
            <span className="n">{k < at ? "✓" : k}</span>{n}
          </li>
        );
      })}
    </ol>
  );
}
