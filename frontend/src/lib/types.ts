export interface Seller { name: string; doc: string; doc_formatted: string; doc_kind: string; address: string; email: string }
export interface HeroSlide { id: number; image: string; mobile: string; title: string; subtitle: string; button_label: string; link: string }
export interface Hero { mode: "text" | "banner" | "carousel"; interval: number; slides: HeroSlide[] }
export interface AdminSlide extends HeroSlide { active: boolean }
export interface AdminHero { mode: Hero["mode"]; interval: number; max_slides: number; wide: [number, number]; tall: [number, number]; slides: AdminSlide[]; note?: string }

export interface Store {
  slug: string; store_name: string; city: string; whatsapp: string; instagram: string; public_url: string; accent: string;
  banner_title: string; banner_text: string; policy: string; hours: string; delivery_eta: string; about: string;
  delivery_fee_cents: number; pickup_enabled: boolean; pickup_address: string; delivery_city_only: boolean; reserve_hours: number; notice_enabled: boolean; notice_text: string; seller: Seller; hero: Hero;
}
export interface AdminProfile extends Store { pix_key: string; pix_key_type: string; pix_name: string; low_stock_default: number; notes?: string[] }

export interface PublicVariant { id: number; option1: string; option2: string; label: string; available: number; price_cents: number; compare_at_cents?: number | null }
export interface PublicProduct {
  id: number; code: string; name: string; category: string; brand: string; price_cents: number; compare_at_cents?: number | null; discount_pct?: number; photo: string; badge: string; available: number;
  option_names: [string, string]; sizes: string[];
  description?: string; photos?: string[]; variants?: PublicVariant[]; related?: PublicProduct[];
}
export interface Catalog {
  items: PublicProduct[]; facets: { categories: string[]; sizes: string[] };
  total: number; page: number; pages: number; limit: number; catalog_total: number;
  counts: { categories: Record<string, number>; sizes: Record<string, number> }; featured: { name: string; photo: string } | null; size_label: string;
}

export interface CartLineInfo {
  variant_id: number; ok: boolean; qty: number; problem?: string; product_id?: number; name?: string; label?: string; option_name?: string; photo?: string; unit_price_cents?: number; compare_at_cents?: number | null; available?: number;
}
export interface CartCheck { lines: CartLineInfo[]; subtotal_cents: number; savings_cents?: number; ok: boolean }

export interface OrderItem { id: number; product_id?: number | null; name: string; label: string; option_name: string; qty: number; unit_price_cents: number; photo: string; sku: string }
export interface OrderEvent { status: string; status_name: string; actor: string; note: string; at: string }
export interface Order {
  id: number; order_no: number; status: string; status_name: string; delivery: "entrega" | "retirada"; steps: string[];
  subtotal_cents: number; shipping_cents: number; total_cents: number; created_at: string; paid_at: string | null; paid_reported: boolean;
  items: OrderItem[]; events: OrderEvent[]; done_at: Record<string, string>; courier: string; eta_date: string; eta_period: string; eta: string; note: string;
  can_return: boolean; return_blocked_reason: string; return_requested: boolean; return_reason: string; return_status: string; version: string;
  commission_bps?: number; platform_fee_cents?: number; merchant_net_cents?: number; profit_cents?: number;
  invoice?: { number: string; key: string; at: string | null } | null;
  is_partner?: boolean; merchant_id?: number; merchant_name?: string; picked_up_at?: string | null;
  customer?: { name: string; phone: string };
  address?: Address & { checked: boolean };
  next_label?: string | null; today?: boolean; late?: boolean;
}
export interface Address { cep: string; street: string; number: string; complement: string; neighborhood: string; city: string; uf: string }
export interface Tracking {
  token: string; status: string; customer: { name: string; phone: string }; delivery: "entrega" | "retirada"; address: Address;
  subtotal_cents: number; shipping_cents: number; total_cents: number; orders: Order[]; store: Store;
  pix: { configured: boolean; code: string; qr_svg: string }; reserve_hours: number; regret_days: number; version: string; marketing_opt_in: boolean;
}

export const STATUS_NAMES: Record<string, string> = {
  aguardando_pagamento: "Aguardando pagamento", pago: "Pagamento confirmado", separando: "Separando o pedido", a_caminho: "Saiu para entrega",
  pronto_retirada: "Pronto para retirada", entregue: "Entregue", cancelado: "Cancelado", devolvido: "Devolvido",
};
export const PERIODS: Record<string, string> = { "": "O dia todo", manha: "De manhã", tarde: "À tarde", noite: "À noite" };
