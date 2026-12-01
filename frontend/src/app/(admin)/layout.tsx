import type { Metadata, Viewport } from "next";
import "@/styles/admin.css";
import "@/styles/ux.css";

export const viewport: Viewport = { themeColor: "#0A0A0A" };
export const metadata: Metadata = { title: "Painel", robots: { index: false, follow: false } };

export default function AdminRoot({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
