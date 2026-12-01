BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TABLE channels (
    id SERIAL NOT NULL, 
    code VARCHAR(30) NOT NULL, 
    name VARCHAR(60) NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    active BOOLEAN NOT NULL, 
    CONSTRAINT pk_channels PRIMARY KEY (id), 
    CONSTRAINT ck_channels_kind CHECK (kind IN ('physical','online')), 
    CONSTRAINT uq_channels_code UNIQUE (code)
);

CREATE TABLE checkouts (
    id SERIAL NOT NULL, 
    token VARCHAR(24) NOT NULL, 
    status VARCHAR(24) NOT NULL, 
    customer_name VARCHAR(80) NOT NULL, 
    customer_phone VARCHAR(15) NOT NULL, 
    delivery VARCHAR(10) NOT NULL, 
    cep VARCHAR(8) NOT NULL, 
    street VARCHAR(120) NOT NULL, 
    number VARCHAR(10) NOT NULL, 
    complement VARCHAR(80) NOT NULL, 
    neighborhood VARCHAR(80) NOT NULL, 
    city VARCHAR(60) NOT NULL, 
    uf VARCHAR(2) NOT NULL, 
    cep_checked BOOLEAN NOT NULL, 
    customer_note VARCHAR(300) NOT NULL, 
    subtotal_cents INTEGER NOT NULL, 
    shipping_cents INTEGER NOT NULL, 
    total_cents INTEGER NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    paid_reported_at TIMESTAMP WITHOUT TIME ZONE, 
    expires_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_checkouts PRIMARY KEY (id), 
    CONSTRAINT ck_checkouts_status CHECK (status IN ('aguardando_pagamento','pago','cancelado','expirado')), 
    CONSTRAINT uq_checkouts_token UNIQUE (token)
);

CREATE TABLE merchants (
    id SERIAL NOT NULL, 
    slug VARCHAR(60) NOT NULL, 
    legal_name VARCHAR(120) NOT NULL, 
    trade_name VARCHAR(80) NOT NULL, 
    doc_type VARCHAR(4) NOT NULL, 
    doc VARCHAR(14) NOT NULL, 
    status VARCHAR(12) NOT NULL, 
    is_platform_owner BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    CONSTRAINT pk_merchants PRIMARY KEY (id), 
    CONSTRAINT ck_merchants_doc_type CHECK (doc_type IN ('CPF','CNPJ')), 
    CONSTRAINT ck_merchants_status CHECK (status IN ('pending','active','suspended')), 
    CONSTRAINT uq_merchants_slug UNIQUE (slug)
);

CREATE TABLE platform_settings (
    key VARCHAR(60) NOT NULL, 
    value TEXT NOT NULL, 
    CONSTRAINT pk_platform_settings PRIMARY KEY (key)
);

CREATE TABLE users (
    id SERIAL NOT NULL, 
    email VARCHAR(120) NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    is_platform_admin BOOLEAN NOT NULL, 
    active BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    last_login_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_users PRIMARY KEY (id), 
    CONSTRAINT uq_users_email UNIQUE (email)
);

CREATE TABLE allocation_defaults (
    merchant_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    mode VARCHAR(10) NOT NULL, 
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

CREATE INDEX ix_allocation_defaults_channel_id ON allocation_defaults (channel_id);

CREATE TABLE api_keys (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    key_prefix VARCHAR(12) NOT NULL, 
    key_hash VARCHAR(64) NOT NULL, 
    scopes VARCHAR(200) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    last_used_at TIMESTAMP WITHOUT TIME ZONE, 
    revoked_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_api_keys PRIMARY KEY (id), 
    CONSTRAINT fk_api_keys_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT uq_api_keys_key_hash UNIQUE (key_hash)
);

CREATE INDEX ix_api_keys_merchant_id ON api_keys (merchant_id);

CREATE TABLE locations (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    address VARCHAR(200) NOT NULL, 
    city VARCHAR(60) NOT NULL, 
    uf VARCHAR(2) NOT NULL, 
    cep VARCHAR(8) NOT NULL, 
    is_default BOOLEAN NOT NULL, 
    active BOOLEAN NOT NULL, 
    CONSTRAINT pk_locations PRIMARY KEY (id), 
    CONSTRAINT ck_locations_kind CHECK (kind IN ('store','warehouse')), 
    CONSTRAINT fk_locations_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT uq_locations_id_merchant_id UNIQUE (id, merchant_id), 
    CONSTRAINT uq_locations_merchant_id_name UNIQUE (merchant_id, name)
);

CREATE INDEX ix_locations_merchant_id ON locations (merchant_id);

CREATE TABLE memberships (
    user_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    role VARCHAR(10) NOT NULL, 
    CONSTRAINT pk_memberships PRIMARY KEY (user_id, merchant_id), 
    CONSTRAINT ck_memberships_role CHECK (role IN ('owner','manager','staff')), 
    CONSTRAINT fk_memberships_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_memberships_user_id FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_memberships_merchant_id ON memberships (merchant_id);

CREATE TABLE merchant_channels (
    merchant_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    enabled BOOLEAN NOT NULL, 
    commission_bps INTEGER NOT NULL, 
    CONSTRAINT pk_merchant_channels PRIMARY KEY (merchant_id, channel_id), 
    CONSTRAINT ck_merchant_channels_commission_bps CHECK (commission_bps BETWEEN 0 AND 10000), 
    CONSTRAINT fk_merchant_channels_channel_id FOREIGN KEY(channel_id) REFERENCES channels (id), 
    CONSTRAINT fk_merchant_channels_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE INDEX ix_merchant_channels_channel_id ON merchant_channels (channel_id);

CREATE TABLE merchant_profiles (
    merchant_id INTEGER NOT NULL, 
    store_name VARCHAR(80) NOT NULL, 
    city VARCHAR(60) NOT NULL, 
    uf VARCHAR(2) NOT NULL, 
    address VARCHAR(200) NOT NULL, 
    email VARCHAR(80) NOT NULL, 
    whatsapp VARCHAR(15) NOT NULL, 
    instagram VARCHAR(30) NOT NULL, 
    hours VARCHAR(80) NOT NULL, 
    delivery_eta VARCHAR(140) NOT NULL, 
    about TEXT NOT NULL, 
    policy TEXT NOT NULL, 
    banner_title VARCHAR(60) NOT NULL, 
    banner_text VARCHAR(160) NOT NULL, 
    accent VARCHAR(7) NOT NULL, 
    public_url VARCHAR(200) NOT NULL, 
    pix_key VARCHAR(77) NOT NULL, 
    pix_key_type VARCHAR(10) NOT NULL, 
    pix_name VARCHAR(25) NOT NULL, 
    delivery_fee_cents INTEGER NOT NULL, 
    reserve_hours INTEGER NOT NULL, 
    pickup_enabled BOOLEAN NOT NULL, 
    pickup_address VARCHAR(200) NOT NULL, 
    delivery_city_only BOOLEAN NOT NULL, 
    low_stock_default INTEGER NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    CONSTRAINT pk_merchant_profiles PRIMARY KEY (merchant_id), 
    CONSTRAINT fk_merchant_profiles_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE TABLE orders (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    checkout_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    delivery VARCHAR(10) NOT NULL, 
    order_no INTEGER NOT NULL, 
    status VARCHAR(24) NOT NULL, 
    subtotal_cents INTEGER NOT NULL, 
    shipping_cents INTEGER NOT NULL, 
    total_cents INTEGER NOT NULL, 
    commission_bps INTEGER NOT NULL, 
    platform_fee_cents INTEGER NOT NULL, 
    merchant_net_cents INTEGER NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    paid_reported_at TIMESTAMP WITHOUT TIME ZONE, 
    paid_at TIMESTAMP WITHOUT TIME ZONE, 
    delivered_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_orders PRIMARY KEY (id), 
    CONSTRAINT ck_orders_status CHECK (status IN ('aguardando_pagamento','pago','separando','a_caminho','pronto_retirada','entregue','cancelado','devolvido')), 
    CONSTRAINT ck_orders_total CHECK (total_cents >= 0), 
    CONSTRAINT fk_orders_channel_id FOREIGN KEY(channel_id) REFERENCES channels (id), 
    CONSTRAINT fk_orders_checkout_id FOREIGN KEY(checkout_id) REFERENCES checkouts (id), 
    CONSTRAINT fk_orders_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT uq_orders_id_merchant_id UNIQUE (id, merchant_id), 
    CONSTRAINT uq_orders_merchant_id_order_no UNIQUE (merchant_id, order_no)
);

CREATE INDEX ix_orders_channel_id ON orders (channel_id);

CREATE INDEX ix_orders_checkout_id ON orders (checkout_id);

CREATE INDEX ix_orders_merchant_id ON orders (merchant_id);

CREATE TABLE outbox_events (
    id SERIAL NOT NULL, 
    merchant_id INTEGER, 
    aggregate_type VARCHAR(30) NOT NULL, 
    aggregate_id VARCHAR(40) NOT NULL, 
    event_type VARCHAR(60) NOT NULL, 
    payload TEXT NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    published_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_outbox_events PRIMARY KEY (id), 
    CONSTRAINT fk_outbox_events_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE INDEX ix_outbox_events_merchant_id ON outbox_events (merchant_id);

CREATE INDEX ix_outbox_events_unpublished ON outbox_events (published_at, id);

CREATE TABLE payments (
    id SERIAL NOT NULL, 
    checkout_id INTEGER NOT NULL, 
    provider VARCHAR(12) NOT NULL, 
    provider_ref VARCHAR(80) NOT NULL, 
    method VARCHAR(12) NOT NULL, 
    amount_cents INTEGER NOT NULL, 
    status VARCHAR(10) NOT NULL, 
    pix_payload TEXT NOT NULL, 
    raw_response TEXT NOT NULL, 
    confirmed_by_user_id INTEGER, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    confirmed_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_payments PRIMARY KEY (id), 
    CONSTRAINT ck_payments_provider CHECK (provider IN ('manual_pix','asaas')), 
    CONSTRAINT ck_payments_status CHECK (status IN ('pending','reported','confirmed','failed','refunded')), 
    CONSTRAINT fk_payments_checkout_id FOREIGN KEY(checkout_id) REFERENCES checkouts (id), 
    CONSTRAINT fk_payments_confirmed_by_user_id FOREIGN KEY(confirmed_by_user_id) REFERENCES users (id)
);

CREATE INDEX ix_payments_checkout_id ON payments (checkout_id);

CREATE INDEX ix_payments_confirmed_by_user_id ON payments (confirmed_by_user_id);

CREATE INDEX ix_payments_provider_ref ON payments (provider, provider_ref);

CREATE TABLE payouts (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    amount_cents INTEGER NOT NULL, 
    status VARCHAR(10) NOT NULL, 
    reference VARCHAR(80) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    paid_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_payouts PRIMARY KEY (id), 
    CONSTRAINT ck_payouts_status CHECK (status IN ('pending','paid','failed')), 
    CONSTRAINT fk_payouts_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT uq_payouts_id_merchant_id UNIQUE (id, merchant_id)
);

CREATE INDEX ix_payouts_merchant_id ON payouts (merchant_id);

CREATE TABLE product_types (
    id SERIAL NOT NULL, 
    merchant_id INTEGER, 
    name VARCHAR(60) NOT NULL, 
    code VARCHAR(3) NOT NULL, 
    label1 VARCHAR(30) NOT NULL, 
    label2 VARCHAR(30) NOT NULL, 
    CONSTRAINT pk_product_types PRIMARY KEY (id), 
    CONSTRAINT fk_product_types_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE INDEX ix_product_types_merchant_id ON product_types (merchant_id);

CREATE TABLE audit_log (
    id SERIAL NOT NULL, 
    merchant_id INTEGER, 
    actor_user_id INTEGER, 
    actor_api_key_id INTEGER, 
    entity VARCHAR(40) NOT NULL, 
    entity_id VARCHAR(40) NOT NULL, 
    action VARCHAR(30) NOT NULL, 
    changes TEXT NOT NULL, 
    ip VARCHAR(45) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    CONSTRAINT pk_audit_log PRIMARY KEY (id), 
    CONSTRAINT fk_audit_log_actor_api_key_id FOREIGN KEY(actor_api_key_id) REFERENCES api_keys (id), 
    CONSTRAINT fk_audit_log_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id), 
    CONSTRAINT fk_audit_log_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE INDEX ix_audit_log_actor_api_key_id ON audit_log (actor_api_key_id);

CREATE INDEX ix_audit_log_actor_user_id ON audit_log (actor_user_id);

CREATE INDEX ix_audit_log_entity ON audit_log (entity, entity_id);

CREATE INDEX ix_audit_log_merchant_id ON audit_log (merchant_id);

CREATE TABLE fulfillments (
    id SERIAL NOT NULL, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    courier VARCHAR(60) NOT NULL, 
    eta_date DATE, 
    eta_period VARCHAR(12) NOT NULL, 
    note VARCHAR(300) NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    CONSTRAINT pk_fulfillments PRIMARY KEY (id), 
    CONSTRAINT fk_fulfillments_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_fulfillments_order_id_merchant_id FOREIGN KEY(order_id, merchant_id) REFERENCES orders (id, merchant_id), 
    CONSTRAINT uq_fulfillments_order_id UNIQUE (order_id)
);

CREATE INDEX ix_fulfillments_merchant_id ON fulfillments (merchant_id);

CREATE TABLE order_events (
    id SERIAL NOT NULL, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    status VARCHAR(24) NOT NULL, 
    note VARCHAR(300) NOT NULL, 
    actor VARCHAR(12) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    CONSTRAINT pk_order_events PRIMARY KEY (id), 
    CONSTRAINT fk_order_events_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_order_events_order_id_merchant_id FOREIGN KEY(order_id, merchant_id) REFERENCES orders (id, merchant_id)
);

CREATE INDEX ix_order_events_merchant_id ON order_events (merchant_id);

CREATE INDEX ix_order_events_order_id ON order_events (order_id);

CREATE TABLE payment_splits (
    id SERIAL NOT NULL, 
    payment_id INTEGER NOT NULL, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    payout_id INTEGER, 
    gross_cents INTEGER NOT NULL, 
    fee_cents INTEGER NOT NULL, 
    net_cents INTEGER NOT NULL, 
    status VARCHAR(10) NOT NULL, 
    CONSTRAINT pk_payment_splits PRIMARY KEY (id), 
    CONSTRAINT ck_payment_splits_status CHECK (status IN ('pending','available','paid_out','refunded')), 
    CONSTRAINT ck_payment_splits_sums CHECK (gross_cents = fee_cents + net_cents), 
    CONSTRAINT fk_payment_splits_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_payment_splits_order_id_merchant_id FOREIGN KEY(order_id, merchant_id) REFERENCES orders (id, merchant_id), 
    CONSTRAINT fk_payment_splits_payment_id FOREIGN KEY(payment_id) REFERENCES payments (id), 
    CONSTRAINT fk_payment_splits_payout_id FOREIGN KEY(payout_id) REFERENCES payouts (id), 
    CONSTRAINT uq_payment_splits_payment_id_order_id UNIQUE (payment_id, order_id)
);

CREATE INDEX ix_payment_splits_merchant_id ON payment_splits (merchant_id);

CREATE INDEX ix_payment_splits_order_id ON payment_splits (order_id);

CREATE INDEX ix_payment_splits_payment_id ON payment_splits (payment_id);

CREATE INDEX ix_payment_splits_payout_id ON payment_splits (payout_id);

CREATE TABLE products (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    type_id INTEGER NOT NULL, 
    code VARCHAR(20) NOT NULL, 
    name VARCHAR(120) NOT NULL, 
    description TEXT NOT NULL, 
    category VARCHAR(80) NOT NULL, 
    brand VARCHAR(80) NOT NULL, 
    supplier VARCHAR(80) NOT NULL, 
    low_stock_threshold INTEGER, 
    price_cents INTEGER NOT NULL, 
    cost_cents INTEGER NOT NULL, 
    active BOOLEAN NOT NULL, 
    published_online BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    CONSTRAINT pk_products PRIMARY KEY (id), 
    CONSTRAINT fk_products_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_products_type_id FOREIGN KEY(type_id) REFERENCES product_types (id), 
    CONSTRAINT uq_products_id_merchant_id UNIQUE (id, merchant_id), 
    CONSTRAINT uq_products_merchant_id_code UNIQUE (merchant_id, code)
);

CREATE INDEX ix_products_merchant_id ON products (merchant_id);

CREATE INDEX ix_products_type_id ON products (type_id);

CREATE TABLE return_requests (
    id SERIAL NOT NULL, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    status VARCHAR(10) NOT NULL, 
    reason VARCHAR(300) NOT NULL, 
    requested_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    resolved_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_return_requests PRIMARY KEY (id), 
    CONSTRAINT ck_return_requests_status CHECK (status IN ('requested','received','refunded','rejected')), 
    CONSTRAINT fk_return_requests_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_return_requests_order_id_merchant_id FOREIGN KEY(order_id, merchant_id) REFERENCES orders (id, merchant_id), 
    CONSTRAINT uq_return_requests_order_id UNIQUE (order_id)
);

CREATE INDEX ix_return_requests_merchant_id ON return_requests (merchant_id);

CREATE TABLE product_photos (
    id SERIAL NOT NULL, 
    product_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    original_path VARCHAR(255) NOT NULL, 
    main_path VARCHAR(255) NOT NULL, 
    alt VARCHAR(160) NOT NULL, 
    CONSTRAINT pk_product_photos PRIMARY KEY (id), 
    CONSTRAINT fk_product_photos_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_product_photos_product_id_merchant_id FOREIGN KEY(product_id, merchant_id) REFERENCES products (id, merchant_id)
);

CREATE INDEX ix_product_photos_merchant_id ON product_photos (merchant_id);

CREATE INDEX ix_product_photos_product_id ON product_photos (product_id);

CREATE TABLE variants (
    id SERIAL NOT NULL, 
    product_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    sku VARCHAR(40) NOT NULL, 
    option1 VARCHAR(40) NOT NULL, 
    option2 VARCHAR(40) NOT NULL, 
    barcode VARCHAR(14) NOT NULL, 
    price_cents INTEGER, 
    cost_cents INTEGER, 
    low_stock_threshold INTEGER, 
    active BOOLEAN NOT NULL, 
    position INTEGER NOT NULL, 
    CONSTRAINT pk_variants PRIMARY KEY (id), 
    CONSTRAINT ck_variants_price CHECK (price_cents IS NULL OR price_cents >= 0), 
    CONSTRAINT fk_variants_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_variants_product_id_merchant_id FOREIGN KEY(product_id, merchant_id) REFERENCES products (id, merchant_id), 
    CONSTRAINT uq_variants_id_merchant_id UNIQUE (id, merchant_id), 
    CONSTRAINT uq_variants_merchant_id_sku UNIQUE (merchant_id, sku)
);

CREATE INDEX ix_variants_merchant_id ON variants (merchant_id);

CREATE INDEX ix_variants_product_id ON variants (product_id);

CREATE TABLE allocation_overrides (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    variant_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    mode VARCHAR(10) NOT NULL, 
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

CREATE INDEX ix_allocation_overrides_channel_id ON allocation_overrides (channel_id);

CREATE INDEX ix_allocation_overrides_merchant_id ON allocation_overrides (merchant_id);

CREATE INDEX ix_allocation_overrides_variant_id ON allocation_overrides (variant_id);

CREATE TABLE stock_buckets (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    variant_id INTEGER NOT NULL, 
    location_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    on_hand INTEGER NOT NULL, 
    reserved INTEGER NOT NULL, 
    version INTEGER NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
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

CREATE INDEX ix_stock_buckets_channel_id ON stock_buckets (channel_id);

CREATE INDEX ix_stock_buckets_location_id ON stock_buckets (location_id);

CREATE INDEX ix_stock_buckets_merchant_id ON stock_buckets (merchant_id);

CREATE INDEX ix_stock_buckets_variant_id ON stock_buckets (variant_id);

CREATE TABLE stock_movements (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    variant_id INTEGER NOT NULL, 
    location_id INTEGER NOT NULL, 
    channel_id INTEGER NOT NULL, 
    delta INTEGER NOT NULL, 
    reason VARCHAR(20) NOT NULL, 
    ref_type VARCHAR(30) NOT NULL, 
    ref_id VARCHAR(40) NOT NULL, 
    group_id VARCHAR(36) NOT NULL, 
    unit_cost_cents INTEGER, 
    unit_price_cents INTEGER, 
    actor_user_id INTEGER, 
    note VARCHAR(200) NOT NULL, 
    idempotency_key VARCHAR(64) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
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

CREATE INDEX ix_stock_movements_actor_user_id ON stock_movements (actor_user_id);

CREATE INDEX ix_stock_movements_channel_id ON stock_movements (channel_id);

CREATE INDEX ix_stock_movements_merchant_id ON stock_movements (merchant_id);

CREATE INDEX ix_stock_movements_variant_created ON stock_movements (variant_id, created_at);

CREATE TABLE stock_reservations (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    bucket_id INTEGER NOT NULL, 
    qty INTEGER NOT NULL, 
    status VARCHAR(10) NOT NULL, 
    ref_type VARCHAR(30) NOT NULL, 
    ref_id VARCHAR(40) NOT NULL, 
    expires_at TIMESTAMP WITHOUT TIME ZONE, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    resolved_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_stock_reservations PRIMARY KEY (id), 
    CONSTRAINT ck_stock_reservations_status CHECK (status IN ('active','committed','released','expired')), 
    CONSTRAINT ck_stock_reservations_qty_positive CHECK (qty > 0), 
    CONSTRAINT fk_stock_reservations_bucket_id_merchant_id FOREIGN KEY(bucket_id, merchant_id) REFERENCES stock_buckets (id, merchant_id), 
    CONSTRAINT fk_stock_reservations_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE INDEX ix_stock_reservations_bucket_id ON stock_reservations (bucket_id);

CREATE INDEX ix_stock_reservations_merchant_id ON stock_reservations (merchant_id);

CREATE INDEX ix_stock_reservations_ref ON stock_reservations (ref_type, ref_id);

CREATE INDEX ix_stock_reservations_status_expires ON stock_reservations (status, expires_at);

CREATE TABLE order_items (
    id SERIAL NOT NULL, 
    order_id INTEGER NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    variant_id INTEGER NOT NULL, 
    reservation_id INTEGER, 
    sku VARCHAR(40) NOT NULL, 
    product_name VARCHAR(120) NOT NULL, 
    option_label VARCHAR(80) NOT NULL, 
    option_name VARCHAR(30) NOT NULL, 
    photo VARCHAR(255) NOT NULL, 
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

CREATE INDEX ix_order_items_merchant_id ON order_items (merchant_id);

CREATE INDEX ix_order_items_order_id ON order_items (order_id);

CREATE INDEX ix_order_items_reservation_id ON order_items (reservation_id);

CREATE INDEX ix_order_items_variant_id ON order_items (variant_id);

INSERT INTO channels (code, name, kind, active) VALUES ('store', 'Balcão da loja', 'physical', true);

INSERT INTO channels (code, name, kind, active) VALUES ('online', 'E-commerce', 'online', true);

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

-- Running upgrade 0001 -> 0002

CREATE TABLE hero_slides (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    image_path VARCHAR(255) NOT NULL, 
    mobile_path VARCHAR(255) NOT NULL, 
    title VARCHAR(60) NOT NULL, 
    subtitle VARCHAR(160) NOT NULL, 
    button_label VARCHAR(30) NOT NULL, 
    link VARCHAR(200) NOT NULL, 
    active BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    CONSTRAINT pk_hero_slides PRIMARY KEY (id), 
    CONSTRAINT fk_hero_slides_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE INDEX ix_hero_slides_merchant_id ON hero_slides (merchant_id);

ALTER TABLE merchant_profiles ADD COLUMN hero_mode VARCHAR(10) DEFAULT 'text' NOT NULL;

ALTER TABLE merchant_profiles ADD COLUMN hero_interval INTEGER DEFAULT '5' NOT NULL;

UPDATE alembic_version SET version_num='0002' WHERE alembic_version.version_num = '0001';

-- Running upgrade 0002 -> 0003

ALTER TABLE merchant_profiles ADD COLUMN notice_enabled BOOLEAN DEFAULT false NOT NULL;

ALTER TABLE merchant_profiles ADD COLUMN notice_text VARCHAR(160) DEFAULT '' NOT NULL;

UPDATE merchant_profiles SET notice_enabled=true, notice_text='Compras feitas para Alumínio-SP chegam em menos de 24 horas.';

UPDATE alembic_version SET version_num='0003' WHERE alembic_version.version_num = '0002';

-- Running upgrade 0003 -> 0004

ALTER TABLE products ADD COLUMN compare_at_cents INTEGER;

UPDATE alembic_version SET version_num='0004' WHERE alembic_version.version_num = '0003';

-- Running upgrade 0004 -> 0005

CREATE TABLE marketing_contacts (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    phone VARCHAR(15) NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    opted_in BOOLEAN NOT NULL, 
    source VARCHAR(12) NOT NULL, 
    opted_in_at TIMESTAMP WITHOUT TIME ZONE, 
    opted_out_at TIMESTAMP WITHOUT TIME ZONE, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    CONSTRAINT pk_marketing_contacts PRIMARY KEY (id), 
    CONSTRAINT uq_marketing_contacts_merchant_id_phone UNIQUE (merchant_id, phone), 
    CONSTRAINT fk_marketing_contacts_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE INDEX ix_marketing_contacts_merchant_id ON marketing_contacts (merchant_id);

CREATE TABLE promo_campaigns (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    title VARCHAR(80) NOT NULL, 
    body TEXT NOT NULL, 
    segment VARCHAR(8) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    CONSTRAINT pk_promo_campaigns PRIMARY KEY (id), 
    CONSTRAINT fk_promo_campaigns_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE INDEX ix_promo_campaigns_merchant_id ON promo_campaigns (merchant_id);

CREATE TABLE outbound_messages (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    dedupe_key VARCHAR(40) NOT NULL, 
    checkout_id INTEGER, 
    campaign_id INTEGER, 
    phone VARCHAR(15) NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    body TEXT NOT NULL, 
    status VARCHAR(10) NOT NULL, 
    attempts INTEGER NOT NULL, 
    error VARCHAR(200) NOT NULL, 
    external_id VARCHAR(80) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    sent_at TIMESTAMP WITHOUT TIME ZONE, 
    CONSTRAINT pk_outbound_messages PRIMARY KEY (id), 
    CONSTRAINT ck_outbound_messages_kind CHECK (kind IN ('compra','promocao')), 
    CONSTRAINT ck_outbound_messages_status CHECK (status IN ('pendente','enviada','falhou','ignorada')), 
    CONSTRAINT uq_outbound_messages_dedupe_key UNIQUE (dedupe_key), 
    CONSTRAINT fk_outbound_messages_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
    CONSTRAINT fk_outbound_messages_checkout_id FOREIGN KEY(checkout_id) REFERENCES checkouts (id), 
    CONSTRAINT fk_outbound_messages_campaign_id FOREIGN KEY(campaign_id) REFERENCES promo_campaigns (id)
);

CREATE INDEX ix_outbound_messages_merchant_id ON outbound_messages (merchant_id);

CREATE INDEX ix_outbound_messages_checkout_id ON outbound_messages (checkout_id);

CREATE INDEX ix_outbound_messages_campaign_id ON outbound_messages (campaign_id);

CREATE TABLE faq_items (
    id SERIAL NOT NULL, 
    merchant_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    question VARCHAR(160) NOT NULL, 
    answer TEXT NOT NULL, 
    active BOOLEAN NOT NULL, 
    CONSTRAINT pk_faq_items PRIMARY KEY (id), 
    CONSTRAINT fk_faq_items_merchant_id FOREIGN KEY(merchant_id) REFERENCES merchants (id)
);

CREATE INDEX ix_faq_items_merchant_id ON faq_items (merchant_id);

UPDATE alembic_version SET version_num='0005' WHERE alembic_version.version_num = '0004';

-- Running upgrade 0005 -> 0006

ALTER TABLE merchants ADD COLUMN plan VARCHAR(12) DEFAULT 'subscription' NOT NULL;

ALTER TABLE merchants ADD COLUMN monthly_fee_cents INTEGER DEFAULT '0' NOT NULL;

ALTER TABLE merchants ADD COLUMN billing_status VARCHAR(10) DEFAULT 'ok' NOT NULL;

ALTER TABLE merchants ADD COLUMN share_buyer_for_invoice BOOLEAN DEFAULT false NOT NULL;

UPDATE merchants SET plan = 'own' WHERE is_platform_owner = true;

ALTER TABLE orders ADD COLUMN invoice_number VARCHAR(9) DEFAULT '' NOT NULL;

ALTER TABLE orders ADD COLUMN invoice_key VARCHAR(44) DEFAULT '' NOT NULL;

ALTER TABLE orders ADD COLUMN invoice_at TIMESTAMP WITHOUT TIME ZONE;

ALTER TABLE orders ADD COLUMN picked_up_at TIMESTAMP WITHOUT TIME ZONE;

UPDATE alembic_version SET version_num='0006' WHERE alembic_version.version_num = '0005';

COMMIT;

