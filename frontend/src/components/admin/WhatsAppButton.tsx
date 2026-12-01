import { waUrl } from "@/lib/whatsapp";

const ICON = "M20 12a8 8 0 0 1-11.9 7L4 20l1.1-4A8 8 0 1 1 20 12zM9 8.5c0 3 2.5 5.5 5.5 5.5l1-1.3-1.7-.9-.8.6a3.4 3.4 0 0 1-1.7-1.7l.6-.8-.9-1.7z";

export function WhatsAppButton({ phone, text, label = "WhatsApp", small = true }: { phone: string; text?: string; label?: string; small?: boolean }) {
  if (!phone) return null;
  return (
    <a className={`btn wa${small ? " small" : ""}`} href={waUrl(phone, text)} target="_blank" rel="noopener noreferrer" aria-label={`${label} (abre o WhatsApp)`}>
      <svg viewBox="0 0 24 24" aria-hidden="true" style={{ width: 16, height: 16, marginRight: 6, verticalAlign: "-3px", fill: "none", stroke: "currentColor", strokeWidth: 2 }}><path d={ICON} /></svg>{label}
    </a>
  );
}
