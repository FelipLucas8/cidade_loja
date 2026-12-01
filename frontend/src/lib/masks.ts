/** Máscaras dos campos. Cada campo só aceita o que faz sentido e se formata enquanto a pessoa digita.
 *  O servidor valida de novo: a máscara é conforto, não segurança. */

const digits = (v: string) => (v || "").replace(/\D/g, "");
const LETTERS = "A-Za-zÀ-ÖØ-öø-ÿ";

export type MaskName = "money" | "int" | "phone" | "cep" | "person" | "city" | "pixname" | "handle" | "url" | "housenum" | "cpfcnpj" | "cpf" | "cnpj" | "email" | "uuid";

function phoneFmt(v: string): string {
  const d = digits(v).slice(0, 11);
  if (!d) return "";
  if (d.length <= 2) return "(" + d;
  if (d.length <= 6) return `(${d.slice(0, 2)}) ${d.slice(2)}`;
  if (d.length <= 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`;
  return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`;
}

const cpf = (v: string) => digits(v).slice(0, 11).replace(/^(\d{3})(\d)/, "$1.$2").replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3").replace(/\.(\d{3})(\d)/, ".$1-$2");
const cnpj = (v: string) => digits(v).slice(0, 14).replace(/^(\d{2})(\d)/, "$1.$2").replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3").replace(/\.(\d{3})(\d)/, ".$1/$2").replace(/(\d{4})(\d)/, "$1-$2");
const name = (v: string, n: number, extra = " '.-") => (v || "").replace(new RegExp(`[^${LETTERS}${extra}]`, "g"), "").replace(/\s{2,}/g, " ").replace(/^\s+/, "").slice(0, n);

export const MASKS: Record<MaskName, { format: (v: string) => string; numeric?: boolean; allow?: RegExp }> = {
  money: {
    numeric: true,
    format: (v) => {
      let d = digits(v).replace(/^0+(?=\d)/, "").slice(0, 9);
      if (!d) return "";
      while (d.length < 3) d = "0" + d;
      return d.slice(0, -2).replace(/\B(?=(\d{3})+(?!\d))/g, ".") + "," + d.slice(-2);
    },
  },
  int: { numeric: true, format: (v) => digits(v).slice(0, 6) },
  phone: { numeric: true, format: phoneFmt },
  cep: { numeric: true, format: (v) => { const d = digits(v).slice(0, 8); return d.length > 5 ? `${d.slice(0, 5)}-${d.slice(5)}` : d; } },
  person: { allow: new RegExp(`[${LETTERS} '.-]`), format: (v) => name(v, 80) },
  city: { allow: new RegExp(`[${LETTERS} '.-]`), format: (v) => name(v, 60) },
  pixname: { allow: new RegExp(`[${LETTERS}0-9 ]`), format: (v) => name(v, 25, "0-9 ") },
  handle: {
    allow: /[A-Za-z0-9._]/,
    format: (v) => (v || "").trim().toLowerCase().replace(/^https?:\/\/(www\.)?instagram\.com\//, "").split("?")[0].replace(/\/+$/, "").replace(/[^a-z0-9._]/g, "").slice(0, 30),
  },
  url: { format: (v) => (v || "").replace(/\s/g, "").toLowerCase().slice(0, 200) },
  housenum: { allow: /[0-9A-Za-z/-]/, format: (v) => (v || "").toUpperCase().replace(/[^0-9A-Z/-]/g, "").slice(0, 10) },
  cpfcnpj: { numeric: true, format: (v) => (digits(v).length <= 11 ? cpf(v) : cnpj(v)) },
  cpf: { numeric: true, format: cpf },
  cnpj: { numeric: true, format: cnpj },
  email: { format: (v) => (v || "").replace(/\s/g, "").toLowerCase().slice(0, 77) },
  uuid: {
    allow: /[0-9a-fA-F-]/,
    format: (v) => {
      const h = (v || "").toLowerCase().replace(/[^0-9a-f]/g, "").slice(0, 32);
      return [h.slice(0, 8), h.slice(8, 12), h.slice(12, 16), h.slice(16, 20), h.slice(20)].filter(Boolean).join("-");
    },
  },
};

/** Máscara da chave Pix conforme o tipo escolhido. */
export function pixMask(kind: string): MaskName {
  return ({ cpf: "cpf", cnpj: "cnpj", phone: "phone", email: "email", random: "uuid" } as Record<string, MaskName>)[kind] ?? "email";
}

export const PIX_KINDS: Record<string, string> = { cpf: "CPF", cnpj: "CNPJ", phone: "Telefone", email: "E-mail", random: "Chave aleatória" };
export const PIX_HINTS: Record<string, string> = { cpf: "000.000.000-00", cnpj: "00.000.000/0000-00", phone: "(15) 99999-9999", email: "loja@email.com", random: "00000000-0000-0000-0000-000000000000" };
