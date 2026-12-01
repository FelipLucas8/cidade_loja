"use client";
import { useSyncExternalStore } from "react";

/** Sacola guardada no navegador (sem cadastro). Só guarda quais opções e quantas; preço e estoque vêm sempre da API. */
export interface CartItem { variant_id: number; qty: number }
const KEY = "dever_cart_v1";
const MAX_PER_ITEM = 10;
let cache: CartItem[] | null = null;
const listeners = new Set<() => void>();
const EMPTY: CartItem[] = [];

function read(): CartItem[] {
  if (cache) return cache;
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) || "[]");
    cache = Array.isArray(raw) ? raw.filter((x) => Number.isInteger(x?.variant_id) && Number.isInteger(x?.qty) && x.qty > 0) : [];
  } catch {
    cache = [];
  }
  return cache!;
}

function write(items: CartItem[]) {
  cache = items;
  try {
    localStorage.setItem(KEY, JSON.stringify(items));
  } catch {}
  listeners.forEach((l) => l());
}

export const cart = {
  get: read,
  add(variant_id: number, qty = 1) {
    const items = [...read()];
    const i = items.findIndex((x) => x.variant_id === variant_id);
    if (i >= 0) items[i] = { variant_id, qty: Math.min(MAX_PER_ITEM, items[i].qty + qty) };
    else items.push({ variant_id, qty: Math.min(MAX_PER_ITEM, qty) });
    write(items);
  },
  set(variant_id: number, qty: number) {
    write(read().map((x) => (x.variant_id === variant_id ? { variant_id, qty: Math.max(1, Math.min(MAX_PER_ITEM, qty)) } : x)));
  },
  remove(variant_id: number) {
    write(read().filter((x) => x.variant_id !== variant_id));
  },
  clear() {
    write([]);
  },
  max: MAX_PER_ITEM,
};

function subscribe(cb: () => void) {
  listeners.add(cb);
  const onStorage = (e: StorageEvent) => {
    if (e.key === KEY) {
      cache = null;
      cb();
    }
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(cb);
    window.removeEventListener("storage", onStorage);
  };
}

export function useCart(): CartItem[] {
  return useSyncExternalStore(subscribe, read, () => EMPTY);
}

export function useCartCount(): number {
  return useCart().reduce((n, x) => n + x.qty, 0);
}
