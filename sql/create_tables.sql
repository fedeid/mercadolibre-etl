-- ==========================================================
-- PROYECTO: Mercado Libre Analytics ETL
-- MOTOR: PostgreSQL
-- OBJETIVO: Creación del modelo de datos
-- ==========================================================


-- TABLA 1: MONEDAS DISPONIBLES

CREATE TABLE IF NOT EXISTS monedas (
    currency_id VARCHAR(10) NOT NULL,
    description TEXT,
    job_run TIMESTAMPTZ NOT NULL,
    source VARCHAR(20) NOT NULL,

    PRIMARY KEY (currency_id, job_run, source)
);


-- TABLA 2: TIPOS DE CAMBIO

CREATE TABLE IF NOT EXISTS tipos_cambio (
    currency_from VARCHAR(10) NOT NULL,
    currency_to VARCHAR(10) NOT NULL,
    rate NUMERIC(20,10) NOT NULL,
    job_run TIMESTAMPTZ NOT NULL,
    source VARCHAR(20) NOT NULL,

    PRIMARY KEY (
        currency_from,
        currency_to,
        job_run,
        source
    ),

    FOREIGN KEY (currency_from, job_run, source)
        REFERENCES monedas(currency_id, job_run, source),

    FOREIGN KEY (currency_to, job_run, source)
        REFERENCES monedas(currency_id, job_run, source),

    CHECK (rate > 0)
);


-- TABLA 3: PUBLICACIONES

CREATE TABLE IF NOT EXISTS publicaciones (
    item_id VARCHAR(30) NOT NULL,
    seller_id BIGINT NOT NULL,
    title TEXT NOT NULL,
    price NUMERIC(18,2) NOT NULL,
    currency_id VARCHAR(10) NOT NULL,
    price_usd NUMERIC(18,2) NOT NULL,
    sold_quantity INTEGER,
    condition VARCHAR(20) NOT NULL,
    has_warranty BOOLEAN,
    shipping_mode VARCHAR(30),
    logistic_type VARCHAR(50),
    free_shipping BOOLEAN,
    store_pick_up BOOLEAN,
    job_run TIMESTAMPTZ NOT NULL,
    source VARCHAR(20) NOT NULL,

    PRIMARY KEY (item_id, job_run, source),

    FOREIGN KEY (currency_id, job_run, source)
        REFERENCES monedas(currency_id, job_run, source),

    CHECK (condition = 'new'),
    CHECK (price >= 0),
    CHECK (price_usd >= 0),
    CHECK (sold_quantity >= 0)
);