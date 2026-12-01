import type { Metadata } from "next";
import { OrderView } from "@/components/OrderView";

export const metadata: Metadata = { title: "Seu pedido", robots: { index: false, follow: false } };

export default async function Pedido({ params }: { params: Promise<{ token: string }> }) {
  return <OrderView token={(await params).token} />;
}
