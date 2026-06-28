# ETL Pipeline — Dados Climáticos Brasileiros

Pipeline ETL que coleta dados climáticos históricos de 10 cidades brasileiras via API [Open-Meteo](https://open-meteo.com/), transforma com Pandas e armazena em PostgreSQL usando SQLAlchemy.

---

## Arquitetura

```
Open-Meteo API
      │
      ▼
  [EXTRACT]  requests → JSON bruto por cidade
      │
      ▼
 [TRANSFORM] Pandas → limpeza, tipagem, colunas derivadas
      │
      ▼
   [LOAD]    SQLAlchemy → PostgreSQL (upsert idempotente)
      │
      ▼
  weather_daily (tabela)
  weather_monthly_summary (view)
  weather_city_ranking (view)
```

---

## Tecnologias

| Camada       | Ferramenta              |
|--------------|-------------------------|
| Extração     | `requests` + Open-Meteo |
| Transformação| `pandas`                |
| Carga        | `SQLAlchemy` + `psycopg2` |
| Banco        | PostgreSQL 16           |
| Testes       | `pytest`                |
| Infra local  | Docker Compose          |

---

## Estrutura do projeto

```
etl-weather/
├── src/
│   ├── etl.py        # Pipeline principal (extract → transform → load)
│   ├── db.py         # Engine SQLAlchemy + DDL do schema
│   ├── config.py     # Cidades, variáveis e configurações
│   └── queries.py    # Consultas analíticas de exemplo
├── tests/
│   └── test_etl.py   # Testes unitários da transformação
├── logs/             # Gerado automaticamente
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

---

## Como rodar

### 1. Clone e instale as dependências

```bash
git clone https://github.com/mathmadrid/etl-weather
cd etl-weather

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure o ambiente

```bash
cp .env.example .env
# Edite .env se quiser mudar a URL do banco ou o período
```

### 3. Suba o PostgreSQL com Docker

```bash
docker compose up -d
# Aguarde o healthcheck ficar healthy (~5s)
```

### 4. Execute o ETL

```bash
cd src
python etl.py
```

Saída esperada:
```
2024-01-15 10:00:00 [INFO] INICIANDO PIPELINE ETL — Open-Meteo → PostgreSQL
2024-01-15 10:00:01 [INFO] Extraindo dados de São Paulo (2023-12-15 → 2024-01-14)
2024-01-15 10:00:02 [INFO]   → 30 registros transformados para São Paulo
2024-01-15 10:00:02 [INFO]   → 30 linhas inseridas no banco
...
2024-01-15 10:00:15 [INFO] PIPELINE CONCLUÍDO — 300 registros inseridos
```

### 5. Explore os dados

```bash
python queries.py
```

### 6. Rode os testes

```bash
pytest tests/ -v
```

---

## Schema do banco

### Tabela `weather_daily`

| Coluna              | Tipo           | Descrição                        |
|---------------------|----------------|----------------------------------|
| `id`                | SERIAL PK      | Chave primária                   |
| `date`              | DATE           | Data da observação               |
| `city`              | VARCHAR(100)   | Nome da cidade                   |
| `state`             | CHAR(2)        | UF                               |
| `latitude`          | NUMERIC(8,4)   | Coordenada geográfica            |
| `longitude`         | NUMERIC(8,4)   | Coordenada geográfica            |
| `temp_max_c`        | NUMERIC(5,2)   | Temperatura máxima (°C)          |
| `temp_min_c`        | NUMERIC(5,2)   | Temperatura mínima (°C)          |
| `temp_mean_c`       | NUMERIC(5,2)   | Temperatura média (°C)           |
| `thermal_range_c`   | NUMERIC(5,2)   | Amplitude térmica (derivada)     |
| `precipitation_mm`  | NUMERIC(7,2)   | Precipitação total (mm)          |
| `windspeed_max_kmh` | NUMERIC(6,2)   | Velocidade máx do vento (km/h)   |
| `sunshine_hours`    | NUMERIC(6,2)   | Horas de sol (derivada)          |
| `loaded_at`         | TIMESTAMPTZ    | Timestamp de carga               |

**Constraint de unicidade:** `(date, city)` — o pipeline é idempotente.

### Views disponíveis

- `weather_monthly_summary` — médias e totais mensais por cidade
- `weather_city_ranking` — ranking geral por temperatura média

---

## Cidades monitoradas

São Paulo, Rio de Janeiro, Brasília, Salvador, Fortaleza, Belo Horizonte, Manaus, Porto Alegre, Recife e Curitiba.

Para adicionar cidades, edite `CITIES` em `src/config.py`.

---

## Decisões de design

- **Idempotência via upsert** — rodar o ETL múltiplas vezes não gera duplicatas (`ON CONFLICT DO NOTHING`).
- **Staging table** — os dados são inseridos primeiro em uma tabela temporária e depois movidos para a final, evitando carga parcial em caso de falha.
- **Rate limit respeitado** — `time.sleep(0.5)` entre cidades para não sobrecarregar a API gratuita.
- **Separação de responsabilidades** — extract, transform e load são funções puras e independentes, fáceis de testar.
- **Logging estruturado** — logs vão para console e para `logs/etl.log` simultaneamente.

---

## Próximos passos sugeridos

- [ ] Adicionar Airflow para orquestrar o ETL diariamente
- [ ] Criar dashboard com Metabase ou Streamlit
- [ ] Adicionar alertas por e-mail em caso de falha
- [ ] Containerizar a aplicação com Docker
- [ ] Adicionar testes de integração com banco em memória (SQLite)
