/** Link que abre o WhatsApp (app ou web) já na conversa com o cliente, com a mensagem pronta. */
export function waUrl(phone: string, text = ""): string {
  let d = (phone || "").replace(/\D/g, "");
  if (d.length === 10 || d.length === 11) d = "55" + d;
  return `https://wa.me/${d}${text ? `?text=${encodeURIComponent(text)}` : ""}`;
}

export const firstName = (n: string) => (n || "").trim().split(/\s+/)[0] || "";
