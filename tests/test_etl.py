"""
Testes unitários do pipeline ETL.
Execute com: pytest tests/test_etl.py -v
"""

import pandas as pd
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../src"))

from etl import transform


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_CITY = {"name": "São Paulo", "state": "SP", "lat": -23.55, "lon": -46.63}

SAMPLE_RAW = {
    "daily": {
        "time": ["2024-01-01", "2024-01-02", "2024-01-03"],
        "temperature_2m_max":  [32.5, 28.0, None],
        "temperature_2m_min":  [22.1, 19.5, None],
        "temperature_2m_mean": [27.3, 23.7, None],
        "precipitation_sum":   [15.2,  0.0,  5.0],
        "windspeed_10m_max":   [18.0, 12.5, 20.0],
        "sunshine_duration":   [21600, 7200,  0.0],  # segundos
    }
}


# ---------------------------------------------------------------------------
# Testes de transformação
# ---------------------------------------------------------------------------

class TestTransform:

    def test_retorna_dataframe(self):
        df = transform(SAMPLE_RAW, SAMPLE_CITY)
        assert isinstance(df, pd.DataFrame)

    def test_remove_linhas_com_temperatura_nula(self):
        df = transform(SAMPLE_RAW, SAMPLE_CITY)
        assert len(df) == 2                    # linha com None deve ser removida
        assert df["temp_max_c"].isna().sum() == 0

    def test_colunas_obrigatorias_presentes(self):
        df = transform(SAMPLE_RAW, SAMPLE_CITY)
        required = [
            "date", "city", "state", "latitude", "longitude",
            "temp_max_c", "temp_min_c", "temp_mean_c",
            "thermal_range_c", "precipitation_mm",
            "windspeed_max_kmh", "sunshine_hours",
        ]
        for col in required:
            assert col in df.columns, f"Coluna ausente: {col}"

    def test_amplitude_termica_calculada_corretamente(self):
        df = transform(SAMPLE_RAW, SAMPLE_CITY)
        row = df.iloc[0]
        expected = round(row["temp_max_c"] - row["temp_min_c"], 2)
        assert row["thermal_range_c"] == expected

    def test_sunshine_convertida_para_horas(self):
        df = transform(SAMPLE_RAW, SAMPLE_CITY)
        assert df.iloc[0]["sunshine_hours"] == 6.0    # 21600s ÷ 3600
        assert df.iloc[1]["sunshine_hours"] == 2.0    # 7200s ÷ 3600

    def test_metadados_cidade_adicionados(self):
        df = transform(SAMPLE_RAW, SAMPLE_CITY)
        assert (df["city"] == "São Paulo").all()
        assert (df["state"] == "SP").all()
        assert (df["latitude"] == -23.55).all()

    def test_coluna_date_e_datetime(self):
        df = transform(SAMPLE_RAW, SAMPLE_CITY)
        assert pd.api.types.is_datetime64_any_dtype(df["date"])

    def test_erro_sem_dados_daily(self):
        with pytest.raises(ValueError, match="Sem dados 'daily'"):
            transform({}, SAMPLE_CITY)

    def test_sem_coluna_sunshine_seconds_no_output(self):
        df = transform(SAMPLE_RAW, SAMPLE_CITY)
        assert "sunshine_seconds" not in df.columns
