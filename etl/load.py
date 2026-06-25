from pathlib import Path
from typing import Dict, Any
import pandas as pd
from psycopg2.extras import execute_batch
from etl.db import pg_connect, mongo_connect
from etl.config import AppConfig
from etl.utils.logging import setup_logging

logger = setup_logging()


def _to_py(v):
    # Converte valores do pandas/numpy para tipos nativos do Python (evita np.float64 virar "np.float64(...)")
    if v is None:
        return None

    # NaN/NaT -> None
    try:
        if pd.isna(v):
            return None
    except Exception:
        pass

    # numpy scalar -> python scalar
    try:
        import numpy as np
        if isinstance(v, np.generic):
            return v.item()
    except Exception:
        pass

    # Timestamp -> datetime python
    if isinstance(v, pd.Timestamp):
        return v.to_pydatetime()

    return v


def ensure_schema_and_tables(pg_conn, schema_sql_path: Path) -> None:
    sql = schema_sql_path.read_text(encoding="utf-8")
    with pg_conn.cursor() as cur:
        cur.execute(sql)
    pg_conn.commit()
    logger.info("Postgres schemas/tables ensured.")


def load_raw_csv_to_bronze(pg_conn, table_fqn: str, df: pd.DataFrame, source_file: str, pk_cols: list[str]) -> None:
    df = df.copy()
    df["source_file"] = source_file
    for c in df.columns:
        df[c] = df[c].astype(str)

    insert_cols = list(df.columns)
    placeholders = ", ".join(["%s"] * len(insert_cols))
    cols_sql = ", ".join(insert_cols)

    conflict_cols = ", ".join(pk_cols + ["source_file"])
    updates = ", ".join([f"{c}=EXCLUDED.{c}" for c in insert_cols if c not in pk_cols and c != "source_file"])

    sql = f"""INSERT INTO {table_fqn} ({cols_sql})
VALUES ({placeholders})
ON CONFLICT ({conflict_cols}) DO UPDATE SET {updates};
"""

    rows = [tuple(_to_py(v) for v in df.loc[i, insert_cols].tolist()) for i in range(len(df))]
    with pg_conn.cursor() as cur:
        execute_batch(cur, sql, rows, page_size=1000)
    pg_conn.commit()
    logger.info(f"Loaded BRONZE {table_fqn}: {len(df)} rows (source_file={source_file}).")


def load_clean_to_silver(pg_conn, table_fqn: str, df: pd.DataFrame, pk: str) -> None:
    df = df.copy()
    insert_cols = list(df.columns)
    placeholders = ", ".join(["%s"] * len(insert_cols))
    cols_sql = ", ".join(insert_cols)
    updates = ", ".join([f"{c}=EXCLUDED.{c}" for c in insert_cols if c != pk])

    sql = f"""INSERT INTO {table_fqn} ({cols_sql})
VALUES ({placeholders})
ON CONFLICT ({pk}) DO UPDATE SET {updates};
"""

    # FIX principal: converte numpy/pandas -> python antes do psycopg2 montar SQL
    rows = [tuple(_to_py(v) for v in df.loc[i, insert_cols].tolist()) for i in range(len(df))]

    with pg_conn.cursor() as cur:
        execute_batch(cur, sql, rows, page_size=1000)
    pg_conn.commit()
    logger.info(f"Loaded SILVER {table_fqn}: {len(df)} rows.")


def build_gold(pg_conn) -> None:
    with pg_conn.cursor() as cur:
        cur.execute("""INSERT INTO gold.dim_customer (customer_id, name, segment, city, state)
SELECT c.customer_id, c.name, c.segment, c.city, c.state
FROM silver.clean_customers c
ON CONFLICT (customer_id) DO UPDATE
SET name=EXCLUDED.name, segment=EXCLUDED.segment, city=EXCLUDED.city, state=EXCLUDED.state;
""")
        cur.execute("""WITH dates AS (
  SELECT DISTINCT transaction_date AS d
  FROM silver.clean_transactions
)
INSERT INTO gold.dim_time (time_key, date, year, month, day, dow)
SELECT
  (EXTRACT(YEAR FROM d)::int * 10000) + (EXTRACT(MONTH FROM d)::int * 100) + EXTRACT(DAY FROM d)::int AS time_key,
  d AS date,
  EXTRACT(YEAR FROM d)::int AS year,
  EXTRACT(MONTH FROM d)::int AS month,
  EXTRACT(DAY FROM d)::int AS day,
  EXTRACT(DOW FROM d)::int AS dow
FROM dates
ON CONFLICT (time_key) DO NOTHING;
""")
        cur.execute("""INSERT INTO gold.fact_transaction (transaction_id, customer_key, time_key, currency, amount, channel, description)
SELECT
  t.transaction_id,
  dc.customer_key,
  dt.time_key,
  t.currency,
  t.amount,
  t.channel,
  t.description
FROM silver.clean_transactions t
JOIN gold.dim_customer dc ON dc.customer_id = t.customer_id
JOIN gold.dim_time dt ON dt.date = t.transaction_date
ON CONFLICT (transaction_id) DO UPDATE SET
  customer_key=EXCLUDED.customer_key,
  time_key=EXCLUDED.time_key,
  currency=EXCLUDED.currency,
  amount=EXCLUDED.amount,
  channel=EXCLUDED.channel,
  description=EXCLUDED.description;
""")
    pg_conn.commit()
    logger.info("Built GOLD dimensions and fact table.")


def store_api_json_in_mongo(cfg: AppConfig, payload: Dict[str, Any]) -> None:
    client = mongo_connect(cfg.mongo)
    db = client["de_pipeline"]
    col = db["raw_api_rates"]
    doc = {"fetched_at": pd.Timestamp.utcnow().isoformat(), "payload": payload}
    col.insert_one(doc)
    client.close()
    logger.info("Stored API JSON in Mongo (raw_api_rates).")