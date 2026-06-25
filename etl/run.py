from pathlib import Path
import pandas as pd
from dotenv import load_dotenv

from etl.config import load_config
from etl.utils.logging import setup_logging
from etl.extract import extract_structured, extract_api_json
from etl.transform import transform
from etl.quality import check_clean_transactions, check_clean_customers
from etl.db import pg_connect
from etl.load import (
    ensure_schema_and_tables,
    load_raw_csv_to_bronze,
    load_clean_to_silver,
    build_gold,
    store_api_json_in_mongo,
)

logger = setup_logging()

def main() -> int:
    # Load .env if present
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if env_path.exists():
        load_dotenv(env_path)

    cfg = load_config()

    # Use transactions_with_errors.csv if you want to see DQ failing
    tx_filename = "transactions.csv"

    # 1) EXTRACT
    raw_tx_csv, raw_cu_csv = extract_structured(cfg.data_input_dir, cfg.data_raw_dir, transactions_filename=tx_filename)
    api_payload = extract_api_json(cfg.rates_api_url, cfg.data_raw_dir)

    # 2) TRANSFORM
    outputs = transform(raw_tx_csv, raw_cu_csv)

    # 3) QUALITY (fail fast)
    check_clean_transactions(outputs.clean_transactions)
    check_clean_customers(outputs.clean_customers)

    # 4) LOAD
    pg = pg_connect(cfg.pg)
    try:
        ensure_schema_and_tables(pg, cfg.base_dir / "sql" / "schema.sql")

        raw_tx_df = pd.read_csv(raw_tx_csv, dtype=str)
        raw_cu_df = pd.read_csv(raw_cu_csv, dtype=str)

        load_raw_csv_to_bronze(pg, "bronze.raw_transactions", raw_tx_df, source_file=raw_tx_csv.name, pk_cols=["transaction_id"])
        load_raw_csv_to_bronze(pg, "bronze.raw_customers", raw_cu_df, source_file=raw_cu_csv.name, pk_cols=["customer_id"])

        load_clean_to_silver(pg, "silver.clean_customers", outputs.clean_customers, pk="customer_id")
        load_clean_to_silver(pg, "silver.clean_transactions", outputs.clean_transactions, pk="transaction_id")

        build_gold(pg)
    finally:
        pg.close()

    store_api_json_in_mongo(cfg, api_payload)

    logger.info("PIPELINE_OK | Completed successfully.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
