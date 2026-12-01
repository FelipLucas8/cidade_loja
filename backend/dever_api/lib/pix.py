"""Pix básico: gera o "Pix copia e cola" (BR Code estático) e o QR Code.

É um Pix estático: o dinheiro cai direto na conta do lojista e o sistema NÃO descobre sozinho que o
pagamento chegou. Quem confirma é a loja, olhando o app do banco.
"""
import re
import unicodedata



def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def _f(tag: str, value: str) -> str:
    return f"{tag}{len(value):02d}{value}"


def clean(text: str, size: int) -> str:
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9 ]+", "", t).strip()[:size]


def _cpf_ok(d: str) -> bool:
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        t = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if int(d[n]) != (t * 10 % 11) % 10:
            return False
    return True


def _cnpj_ok(d: str) -> bool:
    if len(d) != 14 or d == d[0] * 14:
        return False
    for n, w in ((12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]), (13, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])):
        t = sum(int(d[i]) * w[i] for i in range(n))
        if int(d[n]) != (t % 11 < 2 and 0 or 11 - t % 11):
            return False
    return True


KINDS = {"cpf": "CPF", "cnpj": "CNPJ", "phone": "Telefone", "email": "E-mail", "random": "Chave aleatória"}
_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def _phone(d: str) -> str | None:
    """Telefone brasileiro (com ou sem +55, com ou sem 0 na frente) -> +55DDNNNNNNNNN, ou None."""
    if d.startswith("55") and len(d) in (12, 13):
        return "+" + d
    d = d.lstrip("0")
    return "+55" + d if len(d) in (10, 11) and d[0] != "0" else None


def guess_kind(raw: str) -> str:
    k = (raw or "").strip()
    d = re.sub(r"\D", "", k)
    if "@" in k:
        return "email"
    if _UUID.fullmatch(k):
        return "random"
    if k.startswith("+"):
        return "phone"
    if _cpf_ok(d):
        return "cpf"
    if _cnpj_ok(d):
        return "cnpj"
    return "phone" if _phone(d) else "cpf"


def normalize_key(raw: str, kind: str | None = None) -> str:
    """Confere a chave Pix pelo tipo escolhido e devolve no formato que o banco espera. Levanta ValueError explicando o erro."""
    k = (raw or "").strip()
    if not k:
        return ""
    kind = kind if kind in KINDS else guess_kind(k)
    d = re.sub(r"\D", "", k)
    if kind == "email":
        if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", k):
            return k.lower()
        raise ValueError("E-mail da chave Pix inválido. Exemplo: loja@email.com")
    if kind == "random":
        if _UUID.fullmatch(k):
            return k.lower()
        raise ValueError("Chave aleatória inválida. Copie do app do banco: tem 32 letras e números separados por traços.")
    if kind == "cpf":
        if _cpf_ok(d):
            return d
        raise ValueError("CPF inválido. Confira os 11 números.")
    if kind == "cnpj":
        if _cnpj_ok(d):
            return d
        raise ValueError("CNPJ inválido. Confira os 14 números.")
    ph = _phone(d)
    if ph:
        return ph
    raise ValueError("Telefone da chave Pix inválido. Digite o DDD e o número, por exemplo (15) 99999-1234.")


def display_key(key: str, kind: str) -> str:
    """Chave guardada -> como aparece no campo (com máscara)."""
    d = re.sub(r"\D", "", key or "")
    if kind == "cpf" and len(d) == 11:
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
    if kind == "cnpj" and len(d) == 14:
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    if kind == "phone" and key.startswith("+55"):
        n = d[2:]
        return f"({n[:2]}) {n[2:7]}-{n[7:]}" if len(n) == 11 else f"({n[:2]}) {n[2:6]}-{n[6:]}"
    return key or ""


def payload(key: str, name: str, city: str, amount_cents: int, txid: str = "") -> str:
    key = (key or "").strip()
    if not key or len(key) > 77:
        raise ValueError("Chave Pix inválida.")
    account = _f("00", "br.gov.bcb.pix") + _f("01", key)
    body = _f("00", "01") + _f("01", "11") + _f("26", account) + _f("52", "0000") + _f("53", "986")
    if amount_cents > 0:
        body += _f("54", f"{amount_cents / 100:.2f}")
    tx = re.sub(r"[^A-Za-z0-9]", "", txid)[:25] or "***"
    body += _f("58", "BR") + _f("59", clean(name, 25) or "LOJA") + _f("60", clean(city, 15) or "BRASIL") + _f("62", _f("05", tx)) + "6304"
    return body + f"{crc16(body.encode()):04X}"


def qr_svg(code: str) -> str:
    import segno

    svg = segno.make(code, error="m").svg_inline(scale=5, border=2, dark="#111", light="#fff", title="QR Code do Pix")
    return svg