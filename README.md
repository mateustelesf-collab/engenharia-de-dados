Projeto 1 — Engenharia de Dados (Bronze/Silver/Gold + Postgres + Mongo + ETL + Data Quality + Docker)

O que isso prova (em entrevista)
- SQL + modelagem dimensional (dim/fato)
- ETL (extração, transformação, carga)
- Estruturado (CSV) + não estruturado (API JSON)
- Relacional (Postgres) + não relacional (Mongo)
- Idempotência com UPSERT (rodar N vezes sem duplicar)
- Checagens de qualidade (fail fast)
- Execução “rodável” via Docker Compose

Arquitetura (simples)
- Fonte estruturada: data/input/customers.csv + data/input/transactions.csv
- Fonte não estruturada: API de câmbio (JSON)
- Bronze (RAW): Postgres schema bronze.* + cache JSON em data/raw/api_rates.json
- Silver (CLEAN): Postgres schema silver.* (tipos corretos + dedupe)
- Gold (CURATED): Postgres schema gold.* (dim_customer, dim_time, fact_transaction)
- Mongo: de_pipeline.raw_api_rates (JSON bruto com timestamp)

Como rodar (do zero)
1) Subir bancos:
   docker compose up -d

2) Criar ambiente e instalar deps:
   python -m venv .venv
   .venv\Scripts\activate        (Windows)
   source .venv/bin/activate       (Linux/Mac)
   pip install -r requirements.txt

3) Configurar env (opcional):
   copie .env.example para .env

4) Rodar pipeline:
   python etl/run.py
   (alternativa) python -m etl.run

Checagens de qualidade (fail fast)
- transaction_id / customer_id / transaction_date / currency / amount não podem ser nulos
- transaction_id não pode duplicar
- amount não pode ser negativo
- transaction_date precisa ser parseável

Teste de falha (pra mostrar em entrevista)
- Troque o arquivo usado no run.py para transactions_with_errors.csv
  (ele tem: valor negativo, data inválida e duplicata)

Tabelas (Postgres)
BRONZE:
- bronze.raw_transactions
- bronze.raw_customers

SILVER:
- silver.clean_transactions
- silver.clean_customers

GOLD:
- gold.dim_customer
- gold.dim_time
- gold.fact_transaction

Bônus: Prefect (opcional)
Rodar o flow:
   python etl/flow.py
