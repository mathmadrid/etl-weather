"""
Configurações do pipeline ETL.
Edite este arquivo para adicionar cidades ou mudar o período.
"""

from dotenv import load_dotenv
import os

load_dotenv()

# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------
DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/weather_db",
)

# ---------------------------------------------------------------------------
# Período de extração
# ---------------------------------------------------------------------------
DAYS_BACK = int(os.getenv("DAYS_BACK", 30))   # últimos N dias

# ---------------------------------------------------------------------------
# Variáveis climáticas da API Open-Meteo
# Documentação: https://open-meteo.com/en/docs/historical-weather-api
# ---------------------------------------------------------------------------
WEATHER_VARIABLES = [
    "temperature_2m_max",     # temperatura máxima (°C)
    "temperature_2m_min",     # temperatura mínima (°C)
    "temperature_2m_mean",    # temperatura média (°C)
    "precipitation_sum",      # precipitação total (mm)
    "windspeed_10m_max",      # velocidade máx do vento (km/h)
    "sunshine_duration",      # duração do sol (segundos)
]

# ---------------------------------------------------------------------------
# Cidades monitoradas
# ---------------------------------------------------------------------------
CITIES = [
    {"name": "São Paulo",       "state": "SP", "lat": -23.5505, "lon": -46.6333},
    {"name": "Rio de Janeiro",  "state": "RJ", "lat": -22.9068, "lon": -43.1729},
    {"name": "Brasília",        "state": "DF", "lat": -15.7942, "lon": -47.8822},
    {"name": "Salvador",        "state": "BA", "lat": -12.9714, "lon": -38.5014},
    {"name": "Fortaleza",       "state": "CE", "lat":  -3.7172,  "lon": -38.5437},
    {"name": "Belo Horizonte",  "state": "MG", "lat": -19.9191, "lon": -43.9386},
    {"name": "Manaus",          "state": "AM", "lat":  -3.1190,  "lon": -60.0217},
    {"name": "Porto Alegre",    "state": "RS", "lat": -30.0346,  "lon": -51.2177},
    {"name": "Recife",          "state": "PE", "lat":  -8.0476,  "lon": -34.8770},
    {"name": "Curitiba",        "state": "PR", "lat": -25.4290,  "lon": -49.2671},
]
