"""
Gerenciamento do banco de dados.
Cria a engine SQLAlchemy e inicializa o schema.
"""

import logging

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from config import DB_URL

log = logging.getLogger(__name__)


def get_engine() -> Engine:
    """Cria e retorna a engine SQLAlchemy com pool configurado."""
    engine = create_engine(
        DB_URL,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,   # testa conexão antes de usar
        echo=False,
    )
    log.info(f"Conectado ao banco: {DB_URL.split('@')[-1]}")
    return engine


DDL = """
-- Extensão para geração de UUIDs (opcional, mas boa prática)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Tabela principal de dados climáticos diários
CREATE TABLE IF NOT EXISTS weather_daily (
    id               SERIAL PRIMARY KEY,
    date             DATE          NOT NULL,
    city             VARCHAR(100)  NOT NULL,
    state            CHAR(2)       NOT NULL,
    latitude         NUMERIC(8,4)  NOT NULL,
    longitude        NUMERIC(8,4)  NOT NULL,

    -- Temperaturas
    temp_max_c       NUMERIC(5,2),
    temp_min_c       NUMERIC(5,2),
    temp_mean_c      NUMERIC(5,2),
    thermal_range_c  NUMERIC(5,2),

    -- Outros indicadores
    precipitation_mm  NUMERIC(7,2),
    windspeed_max_kmh NUMERIC(6,2),
    sunshine_hours    NUMERIC(6,2),

    -- Auditoria
    loaded_at        TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Garante idempotência: sem duplicatas por (data + cidade)
    CONSTRAINT uq_date_city UNIQUE (date, city)
);

-- Índices para consultas analíticas comuns
CREATE INDEX IF NOT EXISTS ix_weather_date  ON weather_daily (date);
CREATE INDEX IF NOT EXISTS ix_weather_city  ON weather_daily (city);
CREATE INDEX IF NOT EXISTS ix_weather_state ON weather_daily (state);
CREATE INDEX IF NOT EXISTS ix_weather_date_city ON weather_daily (date, city);

-- View: resumo mensal por cidade
CREATE OR REPLACE VIEW weather_monthly_summary AS
SELECT
    city,
    state,
    DATE_TRUNC('month', date)  AS month,
    COUNT(*)                   AS days_count,
    ROUND(AVG(temp_max_c)::numeric,  2) AS avg_temp_max,
    ROUND(AVG(temp_min_c)::numeric,  2) AS avg_temp_min,
    ROUND(AVG(temp_mean_c)::numeric, 2) AS avg_temp_mean,
    ROUND(SUM(precipitation_mm)::numeric, 2) AS total_precipitation_mm,
    ROUND(AVG(windspeed_max_kmh)::numeric, 2) AS avg_windspeed_kmh,
    ROUND(SUM(sunshine_hours)::numeric, 2) AS total_sunshine_hours,
    MAX(temp_max_c)  AS record_high_c,
    MIN(temp_min_c)  AS record_low_c
FROM weather_daily
GROUP BY city, state, DATE_TRUNC('month', date)
ORDER BY month DESC, city;

-- View: ranking de cidades por temperatura média no período
CREATE OR REPLACE VIEW weather_city_ranking AS
SELECT
    city,
    state,
    ROUND(AVG(temp_mean_c)::numeric, 2)      AS avg_temp_c,
    ROUND(SUM(precipitation_mm)::numeric, 2)  AS total_rain_mm,
    ROUND(AVG(sunshine_hours)::numeric, 2)    AS avg_sunshine_h,
    COUNT(*)                                  AS days_loaded,
    MIN(date)                                 AS first_date,
    MAX(date)                                 AS last_date
FROM weather_daily
GROUP BY city, state
ORDER BY avg_temp_c DESC;
"""


def init_db(engine: Engine) -> None:
    """Cria tabelas, índices e views se ainda não existirem."""
    log.info("Inicializando schema do banco...")
    with engine.begin() as conn:
        conn.execute(text(DDL))
    log.info("Schema pronto.")
