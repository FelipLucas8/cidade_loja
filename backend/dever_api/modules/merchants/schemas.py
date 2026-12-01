from __future__ import annotations

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    email: str = Field(max_length=120)
    password: str = Field(max_length=200)


class SlideIn(BaseModel):
    title: str | None = Field(default=None, max_length=120)
    subtitle: str | None = Field(default=None, max_length=300)
    button_label: str | None = Field(default=None, max_length=60)
    link: str | None = Field(default=None, max_length=300)
    active: bool | None = None


class SlideOrderIn(BaseModel):
    ids: list[int] = Field(max_length=20)


class ProfileIn(BaseModel):
    """Todos os campos são opcionais: manda só o que mudou."""

    store_name: str | None = None
    city: str | None = None
    whatsapp: str | None = None
    instagram: str | None = None
    public_url: str | None = None
    accent: str | None = None
    banner_title: str | None = None
    banner_text: str | None = None
    policy: str | None = None
    hours: str | None = None
    delivery_eta: str | None = None
    about: str | None = None
    delivery_fee_cents: int | None = None
    pickup_enabled: bool | None = None
    pickup_address: str | None = None
    delivery_city_only: bool | None = None
    reserve_hours: int | None = None
    low_stock_default: int | None = None
    hero_mode: str | None = None
    hero_interval: int | None = None
    notice_enabled: bool | None = None
    notice_text: str | None = None
    pix_key: str | None = None
    pix_key_type: str | None = None
    pix_name: str | None = None
    seller_name: str | None = None
    seller_doc: str | None = None
    seller_address: str | None = None
    seller_email: str | None = None


class PasswordIn(BaseModel):
    current: str = Field(min_length=1, max_length=200)
    new: str = Field(min_length=1, max_length=200)
