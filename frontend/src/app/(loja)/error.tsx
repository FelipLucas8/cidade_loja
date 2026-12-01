"use client";
export default function Error({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <div className="w empty">
      <h1>{error.message?.length < 140 && !error.message.includes("Server Components") ? error.message : "Não foi possível carregar a página."}</h1>
      <p><button className="btn" onClick={reset}>Tentar de novo</button></p>
    </div>
  );
}
