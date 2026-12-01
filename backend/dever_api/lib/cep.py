"""Confere o CEP e devolve rua, bairro, cidade e UF (ViaCEP, com BrasilAPI de reserva).

Resultado de `lookup`:
  dict  -> CEP existe: {"street", "neighborhood", "city", "uf"} (rua/bairro podem vir vazios em CEP de cidade pequena)
  False -> CEP não existe
  None  -> não deu para conferir agora (sem internet ou serviço fora do ar): a compra segue, marcada como "não conferido"
"""
import json
import re
import unicodedata
import urllib.error
import urllib.request
from functools import lru_cache

TIMEOUT = 3.5


def digits(cep: str) -> str:
    return re.sub(r"\D", "", cep or "")


def _get(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "estoque-dever/0.5", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310  (URL fixa, só o CEP varia e já é só números)
        return json.loads(r.read().decode("utf-8"))


def _viacep(d: str):
    try:
        j = _get(f"https://viacep.com.br/ws/{d}/json/")
    except urllib.error.HTTPError as e:
        return False if e.code in (400, 404) else None
    except Exception:
        return None
    if not isinstance(j, dict):
        return None
    if j.get("erro"):
        return False
    return {"street": (j.get("logradouro") or "").strip(), "neighborhood": (j.get("bairro") or "").strip(), "city": (j.get("localidade") or "").strip(), "uf": (j.get("uf") or "").strip()}


def _brasilapi(d: str):
    try:
        j = _get(f"https://brasilapi.com.br/api/cep/v1/{d}")
    except urllib.error.HTTPError as e:
        return False if e.code == 404 else None
    except Exception:
        return None
    if not isinstance(j, dict) or not j.get("city"):
        return None
    return {"street": (j.get("street") or "").strip(), "neighborhood": (j.get("neighborhood") or "").strip(), "city": (j.get("city") or "").strip(), "uf": (j.get("state") or "").strip()}


@lru_cache(maxsize=512)
def _cached(d: str):
    r = _viacep(d)
    if r is None:
        r = _brasilapi(d)
    return r


def lookup(cep: str):
    d = digits(cep)
    if len(d) != 8 or d == d[0] * 8:
        return False
    r = _cached(d)
    if r is None:
        _cached.cache_clear()  # falha de rede não fica guardada
    return r


def same_city(a: str, b: str) -> bool:
    def norm(t: str) -> str:
        t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
        return re.sub(r"[^a-z0-9]+", " ", t).strip()
    return bool(norm(a)) and norm(a) == norm(b)
