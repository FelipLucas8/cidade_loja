BEGIN TRANSACTION;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

GO

-- Running upgrade  -> 0001

CREATE TABLE channels (
    id INTEGER NOT NULL IDENTITY, 
    code NVARCHAR(30) NOT NULL, 
    name NVARCHAR(60) NOT NULL, 
    kind NVARCHAR(10) NOT NULL, 
    active BIT NOT NULL, 
    CONSTRAINT pk_channels PRIMARY KEY (id), 
    CONSTRAINT ck_channels_kind CHECK (kind IN ('physical','online')), 
    CONSTRAINT uq_channels_code UNIQUE (code)
);

GO

CREATE TABLE checkouts (
    id INTEGER NOT NULL IDENTITY, 
    token NVARCHAR(24) NOT NULL, 
    status NVARCHAR(24) NOT NULL, 
    customer_name NVARCHAR(80) NOT NULL, 
    customer_phone NVARCHAR(15) NOT NULL, 
    delivery NVARCHAR(10) NOT NULL, 
    cep NVARCHAR(8) NOT NULL, 
    street NVARCHAR(120) NOT NULL, 
    number NVARCHAR(10) NOT NULL, 
    complement NVARCHAR(80) NOT NULL, 
    neighborhood NVARCHAR(80) NOT NULL, 
    city NVARCHAR(60) NOT NULL, 
    uf NVARCHAR(2) NOT NULL, 
    cep_checked BIT NOT NULL, 
    customer_note NVARCHAR(300) NOT NULL, 
    subtotal_cents INTEGER NOT NULL, 
    shipping_cents INTEGER NOT NULL, 
    total_cents INTEGER NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    paid_reported_at DATETIME2 NULL, 
    expires_at DATETIME2 NULL, 
    CONSTRAINT pk_checkouts PRIMARY KEY (id), 
    CONSTRAINT ck_checkouts_status CHECK (status IN ('aguardando_pagamento','pago','cancelado','expirado')), 
    CONSTRAINT uq_checkouts_token UNIQUE (token)
);

GO

CREATE TABLE merchants (
    id INTEGER NOT NULL IDENTITY, 
    slug NVARCHAR(60) NOT NULL, 
    legal_name NVARCHAR(120) NOT NULL, 
    trade_name NVARCHAR(80) NOT NULL, 
    doc_type NVARCHAR(4) NOT NULL, 
    doc NVARCHAR(14) NOT NULL, 
    status NVARCHAR(12) NOT NULL, 
    is_platform_owner BIT NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_merchants PRIMARY KEY (id), 
    CONSTRAINT ck_merchants_doc_type CHECK (doc_type IN ('CPF','CNPJ')), 
    CONSTRAINT ck_merchants_status CHECK (status IN ('pending','active','suspended')), 
    CONSTRAINT uq_merchants_slug UNIQUE (slug)
);

GO

CREATE TABLE platform_settings (
    [key] NVARCHAR(60) NOT NULL, 
    value NTEXT NOT NULL, 
    CONSTRAINT pk_platform_settings PRIMARY KEY ([key])
);

GO

CREATE TABLE users (
    id INTEGER NOT NULL IDENTITY, 
    email NVARCHAR(120) NOT NULL, 
    name NVARCHAR(80) NOT NULL, 
    password_hash NVARCHAR(255) NOT NULL, 
    is_platform_admin BIT NOT NULL, 
    active BIT NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    last_login_at DATETIME2 NULL, 
    CONSTRAINT pk_users PRIMARY KEY (id), 
    CONSTRAINT uq_users_email UNIQUE (email)
);

GO

CREATE TABLE allocation_defaults (
    merchant_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    updated_at DATETIME2 NOT NULL, 
    mode NVARCHAR(10) NOT NULL, 
    percent_bp INTEGER NOT NULL, 
    fixed_qty INTEGER NOT NULL, 
    safety_qty INTEGER NOT NULL, 
    CONSTRAINT pk_allocation_defaults PRIMARY KEY (merchant_id, channel_id), 
    CONSTRAINT ck_allocation_defaults_mode CHECK (mode IN ('percent','fixed','all','none')), 
    CONSTRAINT ck_allocation_defaults_non_negative CHECK (fixed_qty >= 0 AND safety_qty >= 0), 
    CONSTRAINT ck_allocation_defaults_percent_bp CHECK (percent_bp BETWEEN 0 AND 10000), 
    CONSTRAINT fk_allocation_defaults_channel_id FOREIGN KEY(channel_id) REFERENCES channels (id), 
    CONSTRAINT fk_allocation_defaults_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_allocation_defaults_channel_id ON allocation_defaults (channel_id);

GO

CREATE TABLE api_keys (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    name NVARCHAR(80) NOT NULL, 
    key_prefix NVARCHAR(12) NOT NULL, 
    key_hash NVARCHAR(64) NOT NULL, 
    scopes NVARCHAR(200) NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    last_used_at DATETIME2 NULL, 
    revoked_at DATETIME2 NULL, 
    CONSTRAINT pk_api_keys PRIMARY KEY (id), 
    CONSTRAINT fk_api_keys_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT uq_api_keys_key_hash UNIQUE (key_hash)
);

GO

CREATE INDEX ix_api_keys_merchant_id ON api_keys (merchant_id);

GO

CREATE TABLE locations (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    name NVARCHAR(80) NOT NULL, 
    kind NVARCHAR(10) NOT NULL, 
    address NVARCHAR(200) NOT NULL, 
    city NVARCHAR(60) NOT NULL, 
    uf NVARCHAR(2) NOT NULL, 
    cep NVARCHAR(8) NOT NULL, 
    is_default BIT NOT NULL, 
    active BIT NOT NULL, 
    CONSTRAINT pk_locations PRIMARY KEY (id), 
    CONSTRAINT ck_locations_kind CHECK (kind IN ('store','warehouse')), 
    CONSTRAINT fk_locations_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT uq_locations_id_merchant_id UNIQUE (id, merchant_id), 
    CONSTRAINT uq_locations_merchant_id_name UNIQUE (merchant_id, name)
);

GO

CREATE INDEX ix_locations_merchant_id ON locations (merchant_id);

GO

CREATE TABLE memberships (
    user_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    role NVARCHAR(10) NOT NULL, 
    CONSTRAINT pk_memberships PRIMARY KEY (user_id, merchant_id), 
    CONSTRAINT ck_memberships_role CHECK (role IN ('owner','manager','staff')), 
    CONSTRAINT fk_memberships_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_memberships_user_id FOREIGN KEY(user_id) REFERENCES users (id)
);

GO

CREATE INDEX ix_memberships_merchant_id ON memberships (merchant_id);

GO

CREATE TABLE merchant_channels (
    merchant_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    enabled BIT NOT NULL, 
    commission_bps INTEGER NOT NULL, 
    CONSTRAINT pk_merchant_channels PRIMARY KEY (merchant_id, channel_id), 
    CONSTRAINT ck_merchant_channels_commission_bps CHECK (commission_bps BETWEEN 0 AND 10000), 
    CONSTRAINT fk_merchant_channels_channel_id FOREIGN KEY(channel_id) REFERENCES channels (id), 
    CONSTRAINT fk_merchant_channels_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_merchant_channels_channel_id ON merchant_channels (channel_id);

GO

CREATE TABLE merchant_profiles (
    merchant_id INTEGER NOT NULL, 
    store_name NVARCHAR(80) NOT NULL, 
    city NVARCHAR(60) NOT NULL, 
    uf NVARCHAR(2) NOT NULL, 
    address NVARCHAR(200) NOT NULL, 
    email NVARCHAR(80) NOT NULL, 
    whatsapp NVARCHAR(15) NOT NULL, 
    instagram NVARCHAR(30) NOT NULL, 
    hours NVARCHAR(80) NOT NULL, 
    delivery_eta NVARCHAR(140) NOT NULL, 
    about NTEXT NOT NULL, 
    policy NTEXT NOT NULL, 
    banner_title NVARCHAR(60) NOT NULL, 
    banner_text NVARCHAR(160) NOT NULL, 
    accent NVARCHAR(7) NOT NULL, 
    public_url NVARCHAR(200) NOT NULL, 
    pix_key NVARCHAR(77) NOT NULL, 
    pix_key_type NVARCHAR(10) NOT NULL, 
    pix_name NVARCHAR(25) NOT NULL, 
    delivery_fee_cents INTEGER NOT NULL, 
    reserve_hours INTEGER NOT NULL, 
    pickup_enabled BIT NOT NULL, 
    pickup_address NVARCHAR(200) NOT NULL, 
    delivery_city_only BIT NOT NULL, 
    low_stock_default INTEGER NOT NULL, 
    updated_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_merchant_profiles PRIMARY KEY (merchant_id), 
    CONSTRAINT fk_merchant_profiles_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE TABLE orders (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    checkout_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    delivery NVARCHAR(10) NOT NULL, 
    order_no INTEGER NOT NULL, 
    status NVARCHAR(24) NOT NULL, 
    subtotal_cents INTEGER NOT NULL, 
    shipping_cents INTEGER NOT NULL, 
    total_cents INTEGER NOT NULL, 
    commission_bps INTEGER NOT NULL, 
    platform_fee_cents INTEGER NOT NULL, 
    merchant_net_cents INTEGER NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    updated_at DATETIME2 NOT NULL, 
    paid_reported_at DATETIME2 NULL, 
    paid_at DATETIME2 NULL, 
    delivered_at DATETIME2 NULL, 
    CONSTRAINT pk_orders PRIMARY KEY (id), 
    CONSTRAINT ck_orders_status CHECK (status IN ('aguardando_pagamento','pago','separando','a_caminho','pronto_retirada','entregue','cancelado','devolvido')), 
    CONSTRAINT ck_orders_total CHECK (total_cents >= 0), 
    CONSTRAINT fk_orders_channel_id FOREIGN KEY(channel_id) REFERENCES channels (id), 
    CONSTRAINT fk_orders_checkout_id FOREIGN KEY(checkout_id) REFERENCES checkouts (id), 
    CONSTRAINT fk_orders_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT uq_orders_id_merchant_id UNIQUE (id, merchant_id), 
    CONSTRAINT uq_orders_merchant_id_order_no UNIQUE (merchant_id, order_no)
);

GO

CREATE INDEX ix_orders_channel_id ON orders (channel_id);

GO

CREATE INDEX ix_orders_checkout_id ON orders (checkout_id);

GO

CREATE INDEX ix_orders_merchant_id ON orders (merchant_id);

GO

CREATE TABLE outbox_events (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NULL, 
    aggregate_type NVARCHAR(30) NOT NULL, 
    aggregate_id NVARCHAR(40) NOT NULL, 
    event_type NVARCHAR(60) NOT NULL, 
    payload NTEXT NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    published_at DATETIME2 NULL, 
    CONSTRAINT pk_outbox_events PRIMARY KEY (id), 
    CONSTRAINT fk_outbox_events_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_outbox_events_merchant_id ON outbox_events (merchant_id);

GO

CREATE INDEX ix_outbox_events_unpublished ON outbox_events (published_at, id);

GO

CREATE TABLE payments (
    id INTEGER NOT NULL IDENTITY, 
    checkout_id INTEGER NOT NULL, 
    provider NVARCHAR(12) NOT NULL, 
    provider_ref NVARCHAR(80) NOT NULL, 
    method NVARCHAR(12) NOT NULL, 
    amount_cents INTEGER NOT NULL, 
    status NVARCHAR(10) NOT NULL, 
    pix_payload NTEXT NOT NULL, 
    raw_response NTEXT NOT NULL, 
    confirmed_by_user_id INTEGER NULL, 
    created_at DATETIME2 NOT NULL, 
    confirmed_at DATETIME2 NULL, 
    CONSTRAINT pk_payments PRIMARY KEY (id), 
    CONSTRAINT ck_payments_provider CHECK (provider IN ('manual_pix','asaas')), 
    CONSTRAINT ck_payments_status CHECK (status IN ('pending','reported','confirmed','failed','refunded')), 
    CONSTRAINT fk_payments_checkout_id FOREIGN KEY(checkout_id) REFERENCES checkouts (id), 
    CONSTRAINT fk_payments_confirmed_by_user_id FOREIGN KEY(confirmed_by_user_id) REFERENCES users (id)
);

GO

CREATE INDEX ix_payments_checkout_id ON payments (checkout_id);

GO

CREATE INDEX ix_payments_confirmed_by_user_id ON payments (confirmed_by_user_id);

GO

CREATE INDEX ix_payments_provider_ref ON payments (provider, provider_ref);

GO

CREATE TABLE payouts (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    amount_cents INTEGER NOT NULL, 
    status NVARCHAR(10) NOT NULL, 
    reference NVARCHAR(80) NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    paid_at DATETIME2 NULL, 
    CONSTRAINT pk_payouts PRIMARY KEY (id), 
    CONSTRAINT ck_payouts_status CHECK (status IN ('pending','paid','failed')), 
    CONSTRAINT fk_payouts_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT uq_payouts_id_merchant_id UNIQUE (id, merchant_id)
);

GO

CREATE INDEX ix_payouts_merchant_id ON payouts (merchant_id);

GO

CREATE TABLE product_types (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NULL, 
    name NVARCHAR(60) NOT NULL, 
    code NVARCHAR(3) NOT NULL, 
    label1 NVARCHAR(30) NOT NULL, 
    label2 NVARCHAR(30) NOT NULL, 
    CONSTRAINT pk_product_types PRIMARY KEY (id), 
    CONSTRAINT fk_product_types_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_product_types_merchant_id ON product_types (merchant_id);

GO

CREATE TABLE audit_log (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NULL, 
    actor_user_id INTEGER NULL, 
    actor_api_key_id INTEGER NULL, 
    entity NVARCHAR(40) NOT NULL, 
    entity_id NVARCHAR(40) NOT NULL, 
    action NVARCHAR(30) NOT NULL, 
    changes NTEXT NOT NULL, 
    ip NVARCHAR(45) NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_audit_log PRIMARY KEY (id), 
    CONSTRAINT fk_audit_log_actor_api_key_id FOREIGN KEY(actor_api_key_id) REFERENCES api_keys (id), 
    CONSTRAINT fk_audit_log_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id), 
    CONSTRAINT fk_audit_log_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_audit_log_actor_api_key_id ON audit_log (actor_api_key_id);

GO

CREATE INDEX ix_audit_log_actor_user_id ON audit_log (actor_user_id);

GO

CREATE INDEX ix_audit_log_entity ON audit_log (entity, entity_id);

GO

CREATE INDEX ix_audit_log_merchant_id ON audit_log (merchant_id);

GO

CREATE TABLE fulfillments (
    id INTEGER NOT NULL IDENTITY, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    courier NVARCHAR(60) NOT NULL, 
    eta_date DATETIME NULL, 
    eta_period NVARCHAR(12) NOT NULL, 
    note NVARCHAR(300) NOT NULL, 
    updated_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_fulfillments PRIMARY KEY (id), 
    CONSTRAINT fk_fulfillments_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_fulfillments_order_id_merchant_id FOREIGN KEY(order_id, merchant_id) REFERENCES orders (id, merchant_id), 
    CONSTRAINT uq_fulfillments_order_id UNIQUE (order_id)
);

GO

CREATE INDEX ix_fulfillments_merchant_id ON fulfillments (merchant_id);

GO

CREATE TABLE order_events (
    id INTEGER NOT NULL IDENTITY, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    status NVARCHAR(24) NOT NULL, 
    note NVARCHAR(300) NOT NULL, 
    actor NVARCHAR(12) NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_order_events PRIMARY KEY (id), 
    CONSTRAINT fk_order_events_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_order_events_order_id_merchant_id FOREIGN KEY(order_id, merchant_id) REFERENCES orders (id, merchant_id)
);

GO

CREATE INDEX ix_order_events_merchant_id ON order_events (merchant_id);

GO

CREATE INDEX ix_order_events_order_id ON order_events (order_id);

GO

CREATE TABLE payment_splits (
    id INTEGER NOT NULL IDENTITY, 
    payment_id INTEGER NOT NULL, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    payout_id INTEGER NULL, 
    gross_cents INTEGER NOT NULL, 
    fee_cents INTEGER NOT NULL, 
    net_cents INTEGER NOT NULL, 
    status NVARCHAR(10) NOT NULL, 
    CONSTRAINT pk_payment_splits PRIMARY KEY (id), 
    CONSTRAINT ck_payment_splits_status CHECK (status IN ('pending','available','paid_out','refunded')), 
    CONSTRAINT ck_payment_splits_sums CHECK (gross_cents = fee_cents + net_cents), 
    CONSTRAINT fk_payment_splits_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_payment_splits_order_id_merchant_id FOREIGN KEY(order_id, merchant_id) REFERENCES orders (id, merchant_id), 
    CONSTRAINT fk_payment_splits_payment_id FOREIGN KEY(payment_id) REFERENCES payments (id), 
    CONSTRAINT fk_payment_splits_payout_id FOREIGN KEY(payout_id) REFERENCES payouts (id), 
    CONSTRAINT uq_payment_splits_payment_id_order_id UNIQUE (payment_id, order_id)
);

GO

CREATE INDEX ix_payment_splits_merchant_id ON payment_splits (merchant_id);

GO

CREATE INDEX ix_payment_splits_order_id ON payment_splits (order_id);

GO

CREATE INDEX ix_payment_splits_payment_id ON payment_splits (payment_id);

GO

CREATE INDEX ix_payment_splits_payout_id ON payment_splits (payout_id);

GO

CREATE TABLE products (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    type_id INTEGER NOT NULL, 
    code NVARCHAR(20) NOT NULL, 
    name NVARCHAR(120) NOT NULL, 
    description NTEXT NOT NULL, 
    category NVARCHAR(80) NOT NULL, 
    brand NVARCHAR(80) NOT NULL, 
    supplier NVARCHAR(80) NOT NULL, 
    low_stock_threshold INTEGER NULL, 
    price_cents INTEGER NOT NULL, 
    cost_cents INTEGER NOT NULL, 
    active BIT NOT NULL, 
    published_online BIT NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    updated_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_products PRIMARY KEY (id), 
    CONSTRAINT fk_products_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_products_type_id FOREIGN KEY(type_id) REFERENCES product_types (id), 
    CONSTRAINT uq_products_id_merchant_id UNIQUE (id, merchant_id), 
    CONSTRAINT uq_products_merchant_id_code UNIQUE (merchant_id, code)
);

GO

CREATE INDEX ix_products_merchant_id ON products (merchant_id);

GO

CREATE INDEX ix_products_type_id ON products (type_id);

GO

CREATE TABLE return_requests (
    id INTEGER NOT NULL IDENTITY, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    status NVARCHAR(10) NOT NULL, 
    reason NVARCHAR(300) NOT NULL, 
    requested_at DATETIME2 NOT NULL, 
    resolved_at DATETIME2 NULL, 
    CONSTRAINT pk_return_requests PRIMARY KEY (id), 
    CONSTRAINT ck_return_requests_status CHECK (status IN ('requested','received','refunded','rejected')), 
    CONSTRAINT fk_return_requests_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_return_requests_order_id_merchant_id FOREIGN KEY(order_id, merchant_id) REFERENCES orders (id, merchant_id), 
    CONSTRAINT uq_return_requests_order_id UNIQUE (order_id)
);

GO

CREATE INDEX ix_return_requests_merchant_id ON return_requests (merchant_id);

GO

CREATE TABLE product_photos (
    id INTEGER NOT NULL IDENTITY, 
    product_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    original_path NVARCHAR(255) NOT NULL, 
    main_path NVARCHAR(255) NOT NULL, 
    alt NVARCHAR(160) NOT NULL, 
    CONSTRAINT pk_product_photos PRIMARY KEY (id), 
    CONSTRAINT fk_product_photos_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_product_photos_product_id_merchant_id FOREIGN KEY(product_id, merchant_id) REFERENCES products (id, merchant_id)
);

GO

CREATE INDEX ix_product_photos_merchant_id ON product_photos (merchant_id);

GO

CREATE INDEX ix_product_photos_product_id ON product_photos (product_id);

GO

CREATE TABLE variants (
    id INTEGER NOT NULL IDENTITY, 
    product_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    sku NVARCHAR(40) NOT NULL, 
    option1 NVARCHAR(40) NOT NULL, 
    option2 NVARCHAR(40) NOT NULL, 
    barcode NVARCHAR(14) NOT NULL, 
    price_cents INTEGER NULL, 
    cost_cents INTEGER NULL, 
    low_stock_threshold INTEGER NULL, 
    active BIT NOT NULL, 
    position INTEGER NOT NULL, 
    CONSTRAINT pk_variants PRIMARY KEY (id), 
    CONSTRAINT ck_variants_price CHECK (price_cents IS NULL OR price_cents >= 0), 
    CONSTRAINT fk_variants_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_variants_product_id_merchant_id FOREIGN KEY(product_id, merchant_id) REFERENCES products (id, merchant_id), 
    CONSTRAINT uq_variants_id_merchant_id UNIQUE (id, merchant_id), 
    CONSTRAINT uq_variants_merchant_id_sku UNIQUE (merchant_id, sku)
);

GO

CREATE INDEX ix_variants_merchant_id ON variants (merchant_id);

GO

CREATE INDEX ix_variants_product_id ON variants (product_id);

GO

CREATE TABLE allocation_overrides (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    variant_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    updated_at DATETIME2 NOT NULL, 
    mode NVARCHAR(10) NOT NULL, 
    percent_bp INTEGER NOT NULL, 
    fixed_qty INTEGER NOT NULL, 
    safety_qty INTEGER NOT NULL, 
    CONSTRAINT pk_allocation_overrides PRIMARY KEY (id), 
    CONSTRAINT ck_allocation_overrides_mode CHECK (mode IN ('percent','fixed','all','none')), 
    CONSTRAINT ck_allocation_overrides_non_negative CHECK (fixed_qty >= 0 AND safety_qty >= 0), 
    CONSTRAINT ck_allocation_overrides_percent_bp CHECK (percent_bp BETWEEN 0 AND 10000), 
    CONSTRAINT fk_allocation_overrides_channel_id FOREIGN KEY(channel_id) REFERENCES channels (id), 
    CONSTRAINT fk_allocation_overrides_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_allocation_overrides_variant_id_merchant_id FOREIGN KEY(variant_id, merchant_id) REFERENCES variants (id, merchant_id), 
    CONSTRAINT uq_allocation_overrides_variant_id_channel_id UNIQUE (variant_id, channel_id)
);

GO

CREATE INDEX ix_allocation_overrides_channel_id ON allocation_overrides (channel_id);

GO

CREATE INDEX ix_allocation_overrides_merchant_id ON allocation_overrides (merchant_id);

GO

CREATE INDEX ix_allocation_overrides_variant_id ON allocation_overrides (variant_id);

GO

CREATE TABLE stock_buckets (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    variant_id INTEGER NOT NULL, 
    location_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    on_hand INTEGER NOT NULL, 
    reserved INTEGER NOT NULL, 
    version INTEGER NOT NULL, 
    updated_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_stock_buckets PRIMARY KEY (id), 
    CONSTRAINT ck_stock_buckets_on_hand_not_negative CHECK (on_hand >= 0), 
    CONSTRAINT ck_stock_buckets_reserved_within_on_hand CHECK (reserved <= on_hand), 
    CONSTRAINT ck_stock_buckets_reserved_not_negative CHECK (reserved >= 0), 
    CONSTRAINT fk_stock_buckets_channel_id FOREIGN KEY(channel_id) REFERENCES channels (id), 
    CONSTRAINT fk_stock_buckets_location_id_merchant_id FOREIGN KEY(location_id, merchant_id) REFERENCES locations (id, merchant_id), 
    CONSTRAINT fk_stock_buckets_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_stock_buckets_variant_id_merchant_id FOREIGN KEY(variant_id, merchant_id) REFERENCES variants (id, merchant_id), 
    CONSTRAINT uq_stock_buckets_id_merchant_id UNIQUE (id, merchant_id), 
    CONSTRAINT uq_stock_buckets_variant_id_location_id_channel_id UNIQUE (variant_id, location_id, channel_id)
);

GO

CREATE INDEX ix_stock_buckets_channel_id ON stock_buckets (channel_id);

GO

CREATE INDEX ix_stock_buckets_location_id ON stock_buckets (location_id);

GO

CREATE INDEX ix_stock_buckets_merchant_id ON stock_buckets (merchant_id);

GO

CREATE INDEX ix_stock_buckets_variant_id ON stock_buckets (variant_id);

GO

CREATE TABLE stock_movements (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    variant_id INTEGER NOT NULL, 
    location_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    delta INTEGER NOT NULL, 
    reason NVARCHAR(20) NOT NULL, 
    ref_type NVARCHAR(30) NOT NULL, 
    ref_id NVARCHAR(40) NOT NULL, 
    group_id NVARCHAR(36) NOT NULL, 
    unit_cost_cents INTEGER NULL, 
    unit_price_cents INTEGER NULL, 
    actor_user_id INTEGER NULL, 
    note NVARCHAR(200) NOT NULL, 
    idempotency_key NVARCHAR(64) NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_stock_movements PRIMARY KEY (id), 
    CONSTRAINT ck_stock_movements_reason CHECK (reason IN ('initial','purchase','adjustment','count','sale','return','reallocation','transfer_in','transfer_out','damage')), 
    CONSTRAINT ck_stock_movements_delta_not_zero CHECK (delta <> 0), 
    CONSTRAINT fk_stock_movements_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id), 
    CONSTRAINT fk_stock_movements_channel_id FOREIGN KEY(channel_id) REFERENCES channels (id), 
    CONSTRAINT fk_stock_movements_location_id_merchant_id FOREIGN KEY(location_id, merchant_id) REFERENCES locations (id, merchant_id), 
    CONSTRAINT fk_stock_movements_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_stock_movements_variant_id_merchant_id FOREIGN KEY(variant_id, merchant_id) REFERENCES variants (id, merchant_id), 
    CONSTRAINT uq_stock_movements_merchant_id_idempotency_key UNIQUE (merchant_id, idempotency_key)
);

GO

CREATE INDEX ix_stock_movements_actor_user_id ON stock_movements (actor_user_id);

GO

CREATE INDEX ix_stock_movements_channel_id ON stock_movements (channel_id);

GO

CREATE INDEX ix_stock_movements_merchant_id ON stock_movements (merchant_id);

GO

CREATE INDEX ix_stock_movements_variant_created ON stock_movements (variant_id, created_at);

GO

CREATE TABLE stock_reservations (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    bucket_id INTEGER NOT NULL, 
    qty INTEGER NOT NULL, 
    status NVARCHAR(10) NOT NULL, 
    ref_type NVARCHAR(30) NOT NULL, 
    ref_id NVARCHAR(40) NOT NULL, 
    expires_at DATETIME2 NULL, 
    created_at DATETIME2 NOT NULL, 
    resolved_at DATETIME2 NULL, 
    CONSTRAINT pk_stock_reservations PRIMARY KEY (id), 
    CONSTRAINT ck_stock_reservations_status CHECK (status IN ('active','committed','released','expired')), 
    CONSTRAINT ck_stock_reservations_qty_positive CHECK (qty > 0), 
    CONSTRAINT fk_stock_reservations_bucket_id_merchant_id FOREIGN KEY(bucket_id, merchant_id) REFERENCES stock_buckets (id, merchant_id), 
    CONSTRAINT fk_stock_reservations_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_stock_reservations_bucket_id ON stock_reservations (bucket_id);

GO

CREATE INDEX ix_stock_reservations_merchant_id ON stock_reservations (merchant_id);

GO

CREATE INDEX ix_stock_reservations_ref ON stock_reservations (ref_type, ref_id);

GO

CREATE INDEX ix_stock_reservations_status_expires ON stock_reservations (status, expires_at);

GO

CREATE TABLE order_items (
    id INTEGER NOT NULL IDENTITY, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    variant_id INTEGER NOT NULL, 
    reservation_id INTEGER NULL, 
    sku NVARCHAR(40) NOT NULL, 
    product_name NVARCHAR(120) NOT NULL, 
    option_label NVARCHAR(80) NOT NULL, 
    option_name NVARCHAR(30) NOT NULL, 
    photo NVARCHAR(255) NOT NULL, 
    qty INTEGER NOT NULL, 
    unit_price_cents INTEGER NOT NULL, 
    unit_cost_cents INTEGER NOT NULL, 
    CONSTRAINT pk_order_items PRIMARY KEY (id), 
    CONSTRAINT ck_order_items_qty_positive CHECK (qty > 0), 
    CONSTRAINT fk_order_items_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_order_items_order_id_merchant_id FOREIGN KEY(order_id, merchant_id) REFERENCES orders (id, merchant_id), 
    CONSTRAINT fk_order_items_reservation_id FOREIGN KEY(reservation_id) REFERENCES stock_reservations (id), 
    CONSTRAINT fk_order_items_variant_id_merchant_id FOREIGN KEY(variant_id, merchant_id) REFERENCES variants (id, merchant_id)
);

GO

CREATE INDEX ix_order_items_merchant_id ON order_items (merchant_id);

GO

CREATE INDEX ix_order_items_order_id ON order_items (order_id);

GO

CREATE INDEX ix_order_items_reservation_id ON order_items (reservation_id);

GO

CREATE INDEX ix_order_items_variant_id ON order_items (variant_id);

GO

SET IDENTITY_INSERT channels ON;

GO

INSERT INTO channels (code, name, kind, active) VALUES (N'store', N'Balcão da loja', N'physical', 1);

GO

INSERT INTO channels (code, name, kind, active) VALUES (N'online', N'E-commerce', N'online', 1);

GO

SET IDENTITY_INSERT channels OFF;

GO

INSERT INTO alembic_version (version_num) OUTPUT inserted.version_num VALUES ('0001');

GO

-- Running upgrade 0001 -> 0002

CREATE TABLE hero_slides (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    image_path NVARCHAR(255) NOT NULL, 
    mobile_path NVARCHAR(255) NOT NULL, 
    title NVARCHAR(60) NOT NULL, 
    subtitle NVARCHAR(160) NOT NULL, 
    button_label NVARCHAR(30) NOT NULL, 
    link NVARCHAR(200) NOT NULL, 
    active BIT NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_hero_slides PRIMARY KEY (id), 
    CONSTRAINT fk_hero_slides_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_hero_slides_merchant_id ON hero_slides (merchant_id);

GO

ALTER TABLE merchant_profiles ADD hero_mode NVARCHAR(10) NOT NULL DEFAULT 'text';

GO

ALTER TABLE merchant_profiles ADD hero_interval INTEGER NOT NULL DEFAULT '5';

GO

UPDATE alembic_version SET version_num='0002' WHERE alembic_version.version_num = '0001';

GO

-- Running upgrade 0002 -> 0003

ALTER TABLE merchant_profiles ADD notice_enabled BIT NOT NULL DEFAULT 0;

GO

ALTER TABLE merchant_profiles ADD notice_text NVARCHAR(160) NOT NULL DEFAULT '';

GO

UPDATE merchant_profiles SET notice_enabled=1, notice_text=N'Compras feitas para Alumínio-SP chegam em menos de 24 horas.';

GO

UPDATE alembic_version SET version_num='0003' WHERE alembic_version.version_num = '0002';

GO

-- Running upgrade 0003 -> 0004

ALTER TABLE products ADD compare_at_cents INTEGER NULL;

GO

UPDATE alembic_version SET version_num='0004' WHERE alembic_version.version_num = '0003';

GO

-- Running upgrade 0004 -> 0005

CREATE TABLE marketing_contacts (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    phone NVARCHAR(15) NOT NULL, 
    name NVARCHAR(80) NOT NULL, 
    opted_in BIT NOT NULL, 
    source NVARCHAR(12) NOT NULL, 
    opted_in_at DATETIME2 NULL, 
    opted_out_at DATETIME2 NULL, 
    created_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_marketing_contacts PRIMARY KEY (id), 
    CONSTRAINT uq_marketing_contacts_merchant_id_phone UNIQUE (merchant_id, phone), 
    CONSTRAINT fk_marketing_contacts_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_marketing_contacts_merchant_id ON marketing_contacts (merchant_id);

GO

CREATE TABLE promo_campaigns (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    title NVARCHAR(80) NOT NULL, 
    body NTEXT NOT NULL, 
    segment NVARCHAR(8) NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    CONSTRAINT pk_promo_campaigns PRIMARY KEY (id), 
    CONSTRAINT fk_promo_campaigns_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_promo_campaigns_merchant_id ON promo_campaigns (merchant_id);

GO

CREATE TABLE outbound_messages (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    kind NVARCHAR(10) NOT NULL, 
    dedupe_key NVARCHAR(40) NOT NULL, 
    checkout_id INTEGER NULL, 
    campaign_id INTEGER NULL, 
    phone NVARCHAR(15) NOT NULL, 
    name NVARCHAR(80) NOT NULL, 
    body NTEXT NOT NULL, 
    status NVARCHAR(10) NOT NULL, 
    attempts INTEGER NOT NULL, 
    error NVARCHAR(200) NOT NULL, 
    external_id NVARCHAR(80) NOT NULL, 
    created_at DATETIME2 NOT NULL, 
    sent_at DATETIME2 NULL, 
    CONSTRAINT pk_outbound_messages PRIMARY KEY (id), 
    CONSTRAINT ck_outbound_messages_kind CHECK (kind IN ('compra','promocao')), 
    CONSTRAINT ck_outbound_messages_status CHECK (status IN ('pendente','enviada','falhou','ignorada')), 
    CONSTRAINT uq_outbound_messages_dedupe_key UNIQUE (dedupe_key), 
    CONSTRAINT fk_outbound_messages_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_outbound_messages_checkout_id FOREIGN KEY(checkout_id) REFERENCES checkouts (id), 
    CONSTRAINT fk_outbound_messages_campaign_id FOREIGN KEY(campaign_id) REFERENCES promo_campaigns (id)
);

GO

CREATE INDEX ix_outbound_messages_merchant_id ON outbound_messages (merchant_id);

GO

CREATE INDEX ix_outbound_messages_checkout_id ON outbound_messages (checkout_id);

GO

CREATE INDEX ix_outbound_messages_campaign_id ON outbound_messages (campaign_id);

GO

CREATE TABLE faq_items (
    id INTEGER NOT NULL IDENTITY, 
    merchant_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    question NVARCHAR(160) NOT NULL, 
    answer NTEXT NOT NULL, 
    active BIT NOT NULL, 
    CONSTRAINT pk_faq_items PRIMARY KEY (id), 
    CONSTRAINT fk_faq_items_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

GO

CREATE INDEX ix_faq_items_merchant_id ON faq_items (merchant_id);

GO

UPDATE alembic_version SET version_num='0005' WHERE alembic_version.version_num = '0004';

GO

-- Running upgrade 0005 -> 0006

ALTER TABLE merchants ADD [plan] NVARCHAR(12) NOT NULL DEFAULT 'subscription';

GO

ALTER TABLE merchants ADD monthly_fee_cents INTEGER NOT NULL DEFAULT '0';

GO

ALTER TABLE merchants ADD billing_status NVARCHAR(10) NOT NULL DEFAULT 'ok';

GO

ALTER TABLE merchants ADD share_buyer_for_invoice BIT NOT NULL DEFAULT 0;

GO

UPDATE merchants SET plan = 'own' WHERE is_platform_owner = 1;

GO

ALTER TABLE orders ADD invoice_number NVARCHAR(9) NOT NULL DEFAULT '';

GO

ALTER TABLE orders ADD invoice_key NVARCHAR(44) NOT NULL DEFAULT '';

GO

ALTER TABLE orders ADD invoice_at DATETIME2 NULL;

GO

ALTER TABLE orders ADD picked_up_at DATETIME2 NULL;

GO

UPDATE alembic_version SET version_num='0006' WHERE alembic_version.version_num = '0005';

GO

COMMIT;

GO

