import pandas as pd
from etl.utils.logging import setup_logging

logger = setup_logging()

class DataQualityError(Exception):
    pass

def check_clean_transactions(df: pd.DataFrame) -> None:
    errors = []

    required = ["transaction_id","customer_id","transaction_date","currency","amount"]
    for c in required:
        if df[c].isna().any():
            errors.append(f"NULL values found in required column: {c}")

    if df["transaction_id"].duplicated().any():
        errors.append("Duplicate transaction_id found in clean transactions.")

    if (df["amount"] < 0).any():
        bad = df[df["amount"] < 0][["transaction_id","amount"]].head(5).to_dict("records")
        errors.append(f"Negative amounts found (sample): {bad}")

    if df["transaction_date"].isna().any():
        errors.append("Unparseable dates found in transaction_date.")

    if errors:
        for e in errors:
            logger.error(f"DQ_FAIL | {e}")
        raise DataQualityError("Data quality checks failed for clean_transactions.")
    logger.info("DQ_OK | clean_transactions passed quality checks.")

def check_clean_customers(df: pd.DataFrame) -> None:
    errors = []
    if df["customer_id"].isna().any():
        errors.append("NULL customer_id in clean_customers.")
    if df["customer_id"].duplicated().any():
        errors.append("Duplicate customer_id in clean_customers.")
    if df["name"].isna().any():
        errors.append("NULL name in clean_customers.")

    if errors:
        for e in errors:
            logger.error(f"DQ_FAIL | {e}")
        raise DataQualityError("Data quality checks failed for clean_customers.")
    logger.info("DQ_OK | clean_customers passed quality checks.")
