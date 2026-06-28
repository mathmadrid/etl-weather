"""
ETL Pipeline — Open-Meteo → PostgreSQL
Extrai dados climáticos históricos de cidades brasileiras via API,
transforma com Pandas e carrega em um banco PostgreSQL.
"""

import logging
import time
from datetime import date, timedelta

import pandas as pd
import requests
from sqlalchemy import text

from config import CITIES, DAYS_BACK, WEATHER_VARIABLES
from db import get_engine, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/etl.log"),
    ],
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# EXTRACT
# ---------------------------------------------------------------------------

BASE_URL = "https://archive-api.open-meteo.com/v1/archive"


def extract(city: dict, start_date: str, end_date: str) -> dict:
    """Chama a API Open-Meteo e retorna o JSON bruto."""
    params = {
        "latitude": city["lat"],
        "longitude": city["lon"],
        "start_date": start_date,
        "end_date": end_date,
        "daily": ",".join(WEATHER_VARIABLES),
        "timezone": "America/Sao_Paulo",
    }
    log.info(f"Extraindo dados de {city['name']} ({start_date} → {end_date})")
    resp = requests.get(BASE_URL, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# TRANSFORM
# ---------------------------------------------------------------------------

def transform(raw: dict, city: dict) -> pd.DataFrame:
    """
    Converte o JSON da API em um DataFrame limpo e tipado.

    Transformações aplicadas:
    - Pivota o dicionário 'daily' em colunas
    - Adiciona colunas de metadados da cidade
    - Converte tipos (datas, floats)
    - Remove linhas com temperatura nula
    - Cria coluna derivada: amplitude térmica diária
    - Renomeia colunas para snake_case legível
    """
    daily = raw.get("daily", {})
    if not daily:
        raise ValueError(f"Sem dados 'daily' para {city['name']}")

    df = pd.DataFrame(daily)

    # Tipos
    df["time"] = pd.to_datetime(df["time"])
    float_cols = [c for c in df.columns if c != "time"]
    df[float_cols] = df[float_cols].apply(pd.to_numeric, errors="coerce")

    # Remove dias sem temperatura (dados ausentes na API)
    df = df.dropna(subset=["temperature_2m_max", "temperature_2m_min"])

    # Coluna derivada
    df["thermal_range_c"] = (
        df["temperature_2m_max"] - df["temperature_2m_min"]
    ).round(2)

    # Metadados da cidade
    df["city"] = city["name"]
    df["state"] = city["state"]
    df["latitude"] = city["lat"]
    df["longitude"] = city["lon"]

    # Renomeia colunas para nomes mais limpos
    df = df.rename(columns={
        "time": "date",
        "temperature_2m_max": "temp_max_c",
        "temperature_2m_min": "temp_min_c",
        "temperature_2m_mean": "temp_mean_c",
        "precipitation_sum": "precipitation_mm",
        "windspeed_10m_max": "windspeed_max_kmh",
        "sunshine_duration": "sunshine_seconds",
    })

    # Coluna derivada legível
    df["sunshine_hours"] = (df["sunshine_seconds"] / 3600).round(2)
    df = df.drop(columns=["sunshine_seconds"], errors="ignore")

    # Reordena colunas
    ordered = [
        "date", "city", "state", "latitude", "longitude",
        "temp_max_c", "temp_min_c", "temp_mean_c", "thermal_range_c",
        "precipitation_mm", "windspeed_max_kmh", "sunshine_hours",
    ]
    df = df[[c for c in ordered if c in df.columns]]

    log.info(f"  → {len(df)} registros transformados para {city['name']}")
    return df


# ---------------------------------------------------------------------------
# LOAD
# ---------------------------------------------------------------------------

def load(df: pd.DataFrame, engine) -> int:
    """
    Carrega o DataFrame no PostgreSQL.
    Usa INSERT ... ON CONFLICT DO NOTHING para idempotência:
    rodar o ETL duas vezes não duplica dados.
    """
    # Salva em tabela staging temporária
    df.to_sql("weather_staging", engine, if_exists="replace",
               index=False, method="multi", chunksize=500)

    # Upsert da staging para a tabela final
    upsert_sql = text("""
        INSERT INTO weather_daily (
            date, city, state, latitude, longitude,
            temp_max_c, temp_min_c, temp_mean_c, thermal_range_c,
            precipitation_mm, windspeed_max_kmh, sunshine_hours
        )
        SELECT
            date, city, state, latitude, longitude,
            temp_max_c, temp_min_c, temp_mean_c, thermal_range_c,
            precipitation_mm, windspeed_max_kmh, sunshine_hours
        FROM weather_staging
        ON CONFLICT (date, city) DO NOTHING
    """)

    with engine.begin() as conn:
        result = conn.execute(upsert_sql)
        inserted = result.rowcount

    log.info(f"  → {inserted} linhas inseridas no banco")
    return inserted


# ---------------------------------------------------------------------------
# ORQUESTRAÇÃO
# ---------------------------------------------------------------------------

def run_pipeline():
    """Executa o ETL completo para todas as cidades configuradas."""
    log.info("=" * 60)
    log.info("INICIANDO PIPELINE ETL — Open-Meteo → PostgreSQL")
    log.info("=" * 60)

    end_date = date.today() - timedelta(days=1)   # API tem delay de 1 dia
    start_date = end_date - timedelta(days=DAYS_BACK)

    engine = get_engine()
    init_db(engine)

    total_inserted = 0
    errors = []

    for city in CITIES:
        try:
            raw = extract(city, str(start_date), str(end_date))
            df = transform(raw, city)
            inserted = load(df, engine)
            total_inserted += inserted
            time.sleep(0.5)   # Respeita rate limit da API gratuita
        except Exception as exc:
            log.error(f"Erro ao processar {city['name']}: {exc}")
            errors.append({"city": city["name"], "error": str(exc)})

    log.info("=" * 60)
    log.info(f"PIPELINE CONCLUÍDO — {total_inserted} registros inseridos")
    if errors:
        log.warning(f"{len(errors)} cidade(s) com erro: "
                    f"{[e['city'] for e in errors]}")
    log.info("=" * 60)
    return total_inserted, errors


if __name__ == "__main__":
    run_pipeline()
