"""Os testes rodam em SQLite por padrão. Para rodar em outro banco: TEST_DATABASE_URL=postgresql+psycopg://..."""
import os

import pytest
import sqlalchemy as sa
from sqlalchemy.orm import Session

import dever_api.models  # noqa: F401
from dever_api.core.db import Base, make_engine
from dever_api.core.seed import seed_channels
from dever_api.modules.catalog.models import Product, ProductType, Variant
from dever_api.modules.merchants.models import Location, Merchant, MerchantProfile


@pytest.fixture()
def engine(tmp_path):
    url = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'test.db'}"
    eng = make_engine(url)
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture()
def session(engine):
    with Session(engine) as s:
        seed_channels(s)
        s.commit()
        yield s
        s.rollback()


def make_shop(session, slug="loja-a", *, skus=("CAM-P", "CAM-M")):
    """Cria um comerciante com um lugar, um produto e variações. Devolve um dict com os ids."""
    m = Merchant(slug=slug, legal_name=f"{slug} ltda", trade_name=slug)
    session.add(m)
    session.flush()
    session.add(MerchantProfile(merchant_id=m.id, store_name=slug))
    loc = Location(merchant_id=m.id, name="Loja Centro", is_default=True)
    pt = ProductType(merchant_id=m.id, name="Roupa", code="ROU", label1="Tamanho", label2="Cor")
    session.add_all([loc, pt])
    session.flush()
    p = Product(merchant_id=m.id, type_id=pt.id, code="ROU-0001", name="Camiseta", price_cents=7990)
    session.add(p)
    session.flush()
    vs = [Variant(product_id=p.id, merchant_id=m.id, sku=s, option1=s.split("-")[1]) for s in skus]
    session.add_all(vs)
    session.flush()
    return {"merchant": m.id, "location": loc.id, "product": p.id, "variants": [v.id for v in vs]}


@pytest.fixture()
def shop(session):
    return make_shop(session)
