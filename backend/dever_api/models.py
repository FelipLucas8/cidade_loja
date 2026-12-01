"""Importa todos os modelos para o Base.metadata conhecer todas as tabelas (usado pelo Alembic e pelos testes)."""
from .core.db import Base  # noqa: F401
from .modules.catalog.models import Product, ProductPhoto, ProductType, Variant  # noqa: F401
from .modules.inventory.models import (  # noqa: F401
    AllocationDefault,
    AllocationOverride,
    StockBucket,
    StockMovement,
    StockReservation,
)
from .modules.merchants.models import (  # noqa: F401
    ApiKey,
    Channel,
    Location,
    Membership,
    Merchant,
    MerchantChannel,
    MerchantProfile,
    User,
)
from .modules.messaging.models import FaqItem, MarketingContact, OutboundMessage, PromoCampaign  # noqa: F401
from .modules.orders.models import Checkout, Fulfillment, Order, OrderEvent, OrderItem, ReturnRequest  # noqa: F401
from .modules.payments.models import Payment, PaymentSplit, Payout  # noqa: F401
from .modules.system.models import AuditLog, OutboxEvent, PlatformSetting  # noqa: F401
