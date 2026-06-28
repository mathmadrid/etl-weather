"""
Exemplos de consultas analíticas nos dados coletados.
Execute após rodar o ETL para explorar os dados.
"""

import pandas as pd
from sqlalchemy import text
from db import get_engine


def run_queries():
    engine = get_engine()

    queries = {
        "Top 5 dias mais quentes": """
            SELECT date, city, state, temp_max_c, precipitation_mm
            FROM weather_daily
            ORDER BY temp_max_c DESC
            LIMIT 5;
        """,

        "Cidades com mais chuva (total do período)": """
            SELECT city, state,
                   ROUND(SUM(precipitation_mm)::numeric, 1) AS total_mm,
                   COUNT(*) AS dias
            FROM weather_daily
            GROUP BY city, state
            ORDER BY total_mm DESC;
        """,

        "Amplitude térmica média por cidade": """
            SELECT city, state,
                   ROUND(AVG(thermal_range_c)::numeric, 2) AS amplitude_media_c,
                   ROUND(MAX(thermal_range_c)::numeric, 2) AS amplitude_max_c
            FROM weather_daily
            GROUP BY city, state
            ORDER BY amplitude_media_c DESC;
        """,

        "Resumo mensal — São Paulo": """
            SELECT month, avg_temp_max, avg_temp_min,
                   total_precipitation_mm, total_sunshine_hours
            FROM weather_monthly_summary
            WHERE city = 'São Paulo'
            ORDER BY month DESC
            LIMIT 12;
        """,

        "Ranking geral de cidades": """
            SELECT city, state, avg_temp_c, total_rain_mm,
                   avg_sunshine_h, days_loaded
            FROM weather_city_ranking;
        """,

        "Dias sem sol (sunshine_hours < 1) por cidade": """
            SELECT city, state,
                   COUNT(*) AS dias_sem_sol,
                   ROUND(100.0 * COUNT(*) / MAX(cnt)::numeric, 1) AS pct
            FROM (
                SELECT city, state,
                       sunshine_hours,
                       COUNT(*) OVER (PARTITION BY city) AS cnt
                FROM weather_daily
            ) sub
            WHERE sunshine_hours < 1
            GROUP BY city, state
            ORDER BY dias_sem_sol DESC;
        """,
    }

    with engine.connect() as conn:
        for title, sql in queries.items():
            print(f"\n{'='*55}")
            print(f"  {title}")
            print("="*55)
            df = pd.read_sql(text(sql), conn)
            print(df.to_string(index=False))


if __name__ == "__main__":
    run_queries()
