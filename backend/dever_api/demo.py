"""Produtos de exemplo (fictícios) com fotos desenhadas e histórico de vendas, só para ver o sistema funcionando.

Todo produto de exemplo tem o fornecedor "Fornecedor exemplo" e a marca "Marca exemplo": é assim que o sistema os reconhece
para remover depois (eles são desativados, nunca apagados, para não quebrar o histórico de vendas).
"""
from __future__ import annotations

import io
import random
import uuid
from datetime import timedelta
from pathlib import Path

import sqlalchemy as sa
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from sqlalchemy.orm import Session

from .core import codes
from .core.db import utcnow
from .lib import images
from .modules.catalog.models import Product, ProductPhoto, ProductType, Variant
from .modules.catalog.service import default_location
from .modules.inventory import service as inv
from .modules.inventory.models import StockMovement
from .modules.merchants import service as merchants

MARK = "Fornecedor exemplo"

# nome, tipo, categoria, preço, custo, variações "opção1/opção2:qtd", cor da peça, forma, descrição
CATALOG = [
    ("Camiseta básica algodão", "Roupas", "Camisetas", 7990, 3200, "P:6, M:10, G:8, GG:3", (30, 60, 110), "tee", "Algodão macio, caimento reto."),
    ("Camiseta oversized", "Roupas", "Camisetas", 9990, 4100, "P:3, M:6, G:5", (120, 30, 45), "tee", "Modelagem ampla, tecido encorpado."),
    ("Vestido midi liso", "Roupas", "Vestidos", 18990, 8200, "P:4, M:5, G:3", (160, 90, 60), "dress", "Corte midi, tecido leve."),
    ("Calça jeans reta", "Roupas", "Calças", 15990, 7000, "38:3, 40:5, 42:4, 44:2", (60, 85, 130), "pants", "Jeans com elastano, cintura média."),
    ("Jaqueta jeans", "Roupas", "Casacos", 22990, 10500, "P:2, M:3, G:2", (75, 100, 140), "tee", "Lavagem média, forro leve."),
    ("Tênis casual branco", "Calçados", "Tênis", 24990, 11800, "37:2, 38:4, 39:5, 40:4, 41:3", (235, 235, 235), "shoe", "Solado macio, couro sintético."),
    ("Sandália rasteira", "Calçados", "Sandálias", 11990, 4800, "35:3, 36:4, 37:4, 38:2", (190, 140, 90), "shoe", "Tiras ajustáveis."),
    ("Bolsa tiracolo", "Acessórios", "Bolsas", 12990, 5200, "Único/Preta:5, Único/Caramelo:4", (35, 35, 35), "bag", "Alça regulável, dois compartimentos."),
    ("Boné aba curva", "Acessórios", "Bonés", 5990, 2000, "Único/Preto:8, Único/Bege:6", (200, 185, 150), "cap", "Ajuste traseiro."),
    ("Fone de ouvido bluetooth", "Eletrônicos", "Áudio", 19990, 9500, "Padrão/Bivolt:7", (25, 25, 30), "phones", "Bateria de até 20 horas."),
    ("Hidratante corporal", "Beleza e cosméticos", "Cuidados com a pele", 4990, 1800, "200 ml/Lavanda:9, 200 ml/Amêndoas:7", (210, 190, 220), "bottle", "Hidratação por 24 horas."),
    ("Café especial em grãos", "Alimentos e bebidas", "Cafés", 3990, 1700, "250 g/Torra média:12, 500 g/Torra média:6", (110, 70, 45), "bag", "Grãos selecionados, torra média."),
]


def draw(shape: str, color: tuple, seed: int, variant: int = 0) -> bytes:
    """Desenha uma peça simples sobre fundo de estúdio, com a marca EXEMPLO para não confundir com foto real."""
    w, h = 1200, 1500
    r = random.Random(seed + variant)
    b1 = (238 - r.randint(0, 10), 235 - r.randint(0, 10), 229 - r.randint(0, 14))
    b2 = tuple(c - 24 for c in b1)
    img = Image.new("RGB", (w, h), b1)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(b1[i] * (1 - t) + b2[i] * t) for i in range(3)))
    dark = tuple(max(0, c - 40) for c in color)
    polys = {
        "tee": [(430, 330), (770, 330), (980, 520), (900, 640), (800, 590), (800, 1130), (400, 1130), (400, 590), (300, 640), (220, 520)],
        "dress": [(470, 330), (730, 330), (780, 520), (900, 1180), (300, 1180), (420, 520)],
        "pants": [(430, 300), (770, 300), (800, 1200), (640, 1200), (600, 620), (560, 1200), (400, 1200)],
        "shoe": [(220, 900), (520, 700), (760, 760), (980, 880), (1000, 1000), (220, 1000)],
        "bag": [(420, 650), (780, 650), (840, 1100), (360, 1100)],
        "cap": [(300, 820), (520, 600), (800, 640), (900, 820), (1040, 860), (1040, 920), (300, 920)],
        "phones": [(360, 700), (440, 520), (760, 520), (840, 700), (790, 700), (730, 580), (470, 580), (410, 700)],
        "bottle": [(540, 420), (660, 420), (660, 560), (760, 640), (760, 1100), (440, 1100), (440, 640), (540, 560)],
    }
    pts = polys.get(shape, polys["tee"])
    shadow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shadow).polygon([(x + 16, y + 28) for x, y in pts], fill=90)
    img.paste((60, 55, 50), mask=shadow.filter(ImageFilter.GaussianBlur(24)))
    d = ImageDraw.Draw(img)
    d.polygon(pts, fill=color)
    if shape in ("tee", "dress"):
        d.ellipse((520, 300, 680, 380), fill=dark)
    if shape == "pants":
        d.line([(600, 620), (600, 300)], fill=dark, width=4)
    if shape == "bag":
        d.arc((460, 430, 740, 760), 180, 360, fill=dark, width=18)
    if shape == "bottle":
        d.rectangle((540, 360, 660, 430), fill=dark)
    try:
        font = ImageFont.load_default(size=34)
    except TypeError:
        font = ImageFont.load_default()
    d.text((w - 220, h - 70), "EXEMPLO", fill=(120, 115, 108), font=font)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=92)
    return buf.getvalue()


def seed_demo(session: Session, media_dir: Path, merchant_id: int | None = None, seed_value: int = 7, with_photos: bool = True) -> int:
    """Cria os produtos de exemplo (se ainda não existirem) com estoque e vendas dos últimos 30 dias. Devolve quantos criou."""
    mid = merchant_id or merchants.default_merchant(session).id
    rnd = random.Random(seed_value)
    loc = default_location(session, mid)
    types = {t.name: t for t in session.scalars(sa.select(ProductType).where(ProductType.merchant_id == mid))}
    have = set(session.scalars(sa.select(Product.name).where(Product.merchant_id == mid, Product.supplier == MARK)))
    now = utcnow()
    created = 0
    for i, (name, tname, cat, price, cost, variants, color, shape, desc) in enumerate(CATALOG):
        if name in have or tname not in types:
            continue
        t = types[tname]
        added_days = rnd.randint(36, 55) if i in (4, 8) else rnd.randint(18, 50)
        p = Product(merchant_id=mid, type_id=t.id, code=codes.next_product_code(session, mid, t.code), name=name, description=desc, category=cat, brand="Marca exemplo", supplier=MARK,
                    price_cents=price, cost_cents=cost, published_online=True, created_at=now - timedelta(days=added_days))
        session.add(p)
        session.flush()
        if with_photos:
            for n in range(2 if i < 3 else 1):
                original, main = images.save_photos(draw(shape, color, seed=i * 11, variant=n), media_dir, f"p{p.id}-{uuid.uuid4().hex[:6]}")
                session.add(ProductPhoto(product_id=p.id, merchant_id=mid, position=n, original_path=original, main_path=main, alt=name))
        for pos, part in enumerate(variants.split(",")):
            label, _, qty = part.strip().partition(":")
            o1, _, o2 = label.partition("/")
            var = Variant(product_id=p.id, merchant_id=mid, sku=codes.unique_sku(session, mid, codes.make_sku(p.code, o1, o2)), option1=o1, option2=o2, position=pos)
            session.add(var)
            session.flush()
            left = int(qty)
            entry = left + rnd.randint(2, 8)  # entrou mais do que sobrou: parte já foi vendida
            inv.receive(session, mid, var.id, loc.id, entry, reason="initial", unit_cost_cents=cost, note="Estoque inicial (exemplo)")
            popularity = rnd.choice([0, 1, 1, 2, 3, 3, 4]) if i not in (4, 8) else 0  # alguns produtos ficam parados de propósito
            for _ in range(entry - left):
                older = added_days > 33 and rnd.random() < 0.4
                day = rnd.randint(min(31, added_days), added_days) if (not popularity or older) else rnd.randint(0, min(29, added_days))
                when = now - timedelta(days=day, hours=rnd.randint(0, 10), minutes=rnd.randint(0, 59))
                disc = rnd.choice([0, 0, 0, 500, 1000])
                mv = inv.sell_counter(session, mid, var.id, loc.id, 1, unit_price_cents=max(price - disc, cost), unit_cost_cents=cost, note="venda de exemplo")
                mv.created_at = when
        created += 1
    session.flush()
    return created


def remove_demo(session: Session, merchant_id: int | None = None) -> int:
    """Desativa os produtos de exemplo (somem da loja e do painel de estoque, o histórico fica)."""
    mid = merchant_id or merchants.default_merchant(session).id
    ps = list(session.scalars(sa.select(Product).where(Product.merchant_id == mid, Product.supplier == MARK, Product.active.is_(True))))
    for p in ps:
        p.active = False
        p.published_online = False
    return len(ps)


# ------------------------------------------------------------------ produtos aleatórios
# nome base, tipo, categoria, faixa de preço (centavos), tamanhos/opções, forma, descrição
BASES = [
    ("Camiseta básica", "Roupas", "Camisetas", (4990, 8990), "P M G GG", "tee", "Algodão macio, caimento reto."),
    ("Camiseta estampada", "Roupas", "Camisetas", (6990, 10990), "P M G GG", "tee", "Estampa frontal, malha 100% algodão."),
    ("Regata canelada", "Roupas", "Camisetas", (3990, 6990), "P M G", "tee", "Tecido canelado que acompanha o corpo."),
    ("Camisa social", "Roupas", "Camisas", (11990, 17990), "P M G GG", "tee", "Tecido leve, não amassa fácil."),
    ("Camisa de linho", "Roupas", "Camisas", (14990, 21990), "P M G", "tee", "Linho fresco para o calor."),
    ("Blusa de tricô", "Roupas", "Blusas", (10990, 15990), "P M G", "tee", "Tricô macio, gola redonda."),
    ("Moletom com capuz", "Roupas", "Casacos", (16990, 24990), "P M G GG", "tee", "Flanelado por dentro, bolso canguru."),
    ("Jaqueta corta-vento", "Roupas", "Casacos", (17990, 26990), "P M G", "tee", "Leve e resistente à garoa."),
    ("Vestido curto", "Roupas", "Vestidos", (13990, 19990), "P M G", "dress", "Corte solto, tecido fluido."),
    ("Vestido longo", "Roupas", "Vestidos", (19990, 28990), "P M G", "dress", "Comprimento até o tornozelo."),
    ("Saia plissada", "Roupas", "Saias", (9990, 14990), "P M G", "dress", "Cintura com elástico, plissado fixo."),
    ("Calça jeans", "Roupas", "Calças", (13990, 19990), "36 38 40 42 44", "pants", "Jeans com elastano, cintura média."),
    ("Calça de alfaiataria", "Roupas", "Calças", (15990, 22990), "36 38 40 42 44", "pants", "Caimento reto, zíper e botão."),
    ("Bermuda de sarja", "Roupas", "Bermudas", (7990, 11990), "38 40 42 44", "pants", "Sarja com elastano."),
    ("Short de moletom", "Roupas", "Bermudas", (5990, 8990), "P M G", "pants", "Cordão ajustável na cintura."),
    ("Tênis casual", "Calçados", "Tênis", (17990, 27990), "37 38 39 40 41", "shoe", "Solado macio, palmilha anatômica."),
    ("Tênis esportivo", "Calçados", "Tênis", (22990, 34990), "38 39 40 41 42", "shoe", "Amortecimento para caminhada e corrida leve."),
    ("Sandália rasteira", "Calçados", "Sandálias", (8990, 13990), "35 36 37 38 39", "shoe", "Tiras ajustáveis."),
    ("Chinelo slide", "Calçados", "Chinelos", (4990, 7990), "36 38 40 42", "shoe", "Solado antiderrapante."),
    ("Bota de couro", "Calçados", "Botas", (24990, 36990), "36 37 38 39 40", "shoe", "Cano curto, zíper lateral."),
    ("Bolsa tiracolo", "Acessórios", "Bolsas", (9990, 15990), "Único", "bag", "Alça regulável, dois compartimentos."),
    ("Mochila urbana", "Acessórios", "Bolsas", (12990, 19990), "Único", "bag", "Compartimento para notebook de 15 polegadas."),
    ("Boné aba reta", "Acessórios", "Bonés", (4990, 7990), "Único", "cap", "Ajuste traseiro."),
    ("Cinto de couro", "Acessórios", "Cintos", (5990, 9990), "Único", "bag", "Fivela metálica."),
    ("Fone de ouvido", "Eletrônicos", "Áudio", (12990, 22990), "Padrão", "phones", "Conexão bluetooth, bateria de até 20 horas."),
]
COLORS = [("preto", (35, 35, 38)), ("branco", (236, 236, 232)), ("azul-marinho", (30, 50, 100)), ("vinho", (110, 30, 50)), ("verde-musgo", (75, 95, 60)), ("bege", (205, 190, 160)),
          ("cinza", (130, 132, 138)), ("caramelo", (175, 120, 70)), ("rosa", (215, 150, 165)), ("mostarda", (200, 160, 50)), ("terracota", (170, 90, 65)), ("jeans claro", (110, 140, 185))]


def _preco_de(price: int, rnd: random.Random) -> int | None:
    """Um em cada quatro produtos de exemplo aparece com desconto (preço original riscado, terminando em 90)."""
    if rnd.random() >= 0.25:
        return None
    return int(price * rnd.choice([1.15, 1.25, 1.4])) // 100 * 100 - 10


def seed_random(session: Session, media_dir: Path, count: int = 30, merchant_id: int | None = None, rng: random.Random | None = None, with_photos: bool = True) -> int:
    """Cadastra `count` produtos fictícios diferentes a cada vez, para testar a loja e os relatórios.

    Levam a marca de exemplo (fornecedor "Fornecedor exemplo"), então o botão que apaga os exemplos também os tira da loja.
    """
    mid = merchant_id or merchants.default_merchant(session).id
    rnd = rng or random.Random()
    loc = default_location(session, mid)
    types = {t.name: t for t in session.scalars(sa.select(ProductType).where(ProductType.merchant_id == mid))}
    taken = set(session.scalars(sa.select(Product.name).where(Product.merchant_id == mid)))
    combos = [(b, c) for b in BASES if b[1] in types for c in COLORS if f"{b[0]} {c[0]}" not in taken]
    rnd.shuffle(combos)
    created = 0
    for (name, tname, cat, (lo, hi), options, shape, desc), (cname, rgb) in combos[:count]:
        t = types[tname]
        price = rnd.randrange(lo, hi + 1, 100)  # os limites já terminam em 90
        cost = int(price * rnd.uniform(0.35, 0.55))
        full = f"{name} {cname}"
        p = Product(merchant_id=mid, type_id=t.id, code=codes.next_product_code(session, mid, t.code), name=full, description=desc, category=cat, brand="Marca exemplo", supplier=MARK,
                    price_cents=price, compare_at_cents=_preco_de(price, rnd), cost_cents=cost, published_online=True)
        session.add(p)
        session.flush()
        if with_photos:
            for n in range(rnd.choice([1, 1, 2])):
                original, main = images.save_photos(draw(shape, rgb, seed=rnd.randint(0, 10_000), variant=n), media_dir, f"p{p.id}-{uuid.uuid4().hex[:6]}")
                session.add(ProductPhoto(product_id=p.id, merchant_id=mid, position=n, original_path=original, main_path=main, alt=full))
        for pos, o1 in enumerate(options.split()):
            o2 = cname.capitalize() if o1 == "Único" else ""
            var = Variant(product_id=p.id, merchant_id=mid, sku=codes.unique_sku(session, mid, codes.make_sku(p.code, o1, o2)), option1=o1, option2=o2, position=pos)
            session.add(var)
            session.flush()
            qty = rnd.choice([0, 1, 2, 3, 4, 5, 6, 8, 10, 12])
            if qty:
                inv.receive(session, mid, var.id, loc.id, qty, reason="initial", unit_cost_cents=cost, note="Estoque inicial (exemplo aleatório)")
        created += 1
    session.flush()
    return created
