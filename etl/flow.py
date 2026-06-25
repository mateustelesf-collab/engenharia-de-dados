from pathlib import Path
from dotenv import load_dotenv
from prefect import flow, task
import pandas as pd

from etl.config import load_config
from etl.extract import extract_structured, extract_api_json
from etl.transform import transform
from etl.quality import check_clean_transactions, check_clean_customers
from etl.db import pg_connect
from etl.load import ensure_schema_and_tables, load_raw_csv_to_bronze, load_clean_to_silver, build_gold, store_api_json_in_mongo

@task
def t_extract_structured(tx_filename: str):
    cfg = load_config()
    return extract_structured(cfg.data_input_dir, cfg.data_raw_dir, transactions_filename=tx_filename)

@task
def t_extract_api():
    cfg = load_config()
    return extract_api_json(cfg.rates_api_url, cfg.data_raw_dir)

@task
def t_transform(raw_tx, raw_cu):
    return transform(raw_tx, raw_cu)

@task
def t_quality(outputs):
    check_clean_transactions(outputs.clean_transactions)
    check_clean_customers(outputs.clean_customers)

@task
def t_load(raw_tx, raw_cu, outputs, api_payload):
    cfg = load_config()
    pg = pg_connect(cfg.pg)
    try:
        ensure_schema_and_tables(pg, cfg.base_dir / "sql" / "schema.sql")
        raw_tx_df = pd.read_csv(raw_tx, dtype=str)
        raw_cu_df = pd.read_csv(raw_cu, dtype=str)
        load_raw_csv_to_bronze(pg, "bronze.raw_transactions", raw_tx_df, source_file=Path(raw_tx).name, pk_cols=["transaction_id"])
        load_raw_csv_to_bronze(pg, "bronze.raw_customers", raw_cu_df, source_file=Path(raw_cu).name, pk_cols=["customer_id"])
        load_clean_to_silver(pg, "silver.clean_customers", outputs.clean_customers, pk="customer_id")
        load_clean_to_silver(pg, "silver.clean_transactions", outputs.clean_transactions, pk="transaction_id")
        build_gold(pg)
    finally:
        pg.close()

    store_api_json_in_mongo(cfg, api_payload)

@flow(name="de_project_pipeline")
def de_pipeline(tx_filename: str = "transactions.csv"):
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if env_path.exists():
        load_dotenv(env_path)

    raw_tx, raw_cu = t_extract_structured(tx_filename)
    api_payload = t_extract_api()
    outputs = t_transform(raw_tx, raw_cu)
    t_quality(outputs)
    t_load(raw_tx, raw_cu, outputs, api_payload)

if __name__ == "__main__":
    de_pipeline()
