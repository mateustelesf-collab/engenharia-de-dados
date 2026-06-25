from dataclasses import dataclass
from pathlib import Path
import pandas as pd
from etl.utils.logging import setup_logging

logger = setup_logging()

@dataclass(frozen=True)
class CleanOutputs:
    clean_transactions: pd.DataFrame
    clean_customers: pd.DataFrame

def _standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]
    return df

def transform(raw_tx_csv: Path, raw_cu_csv: Path) -> CleanOutputs:
    tx = pd.read_csv(raw_tx_csv, dtype=str)
    cu = pd.read_csv(raw_cu_csv, dtype=str)

    tx = _standardize_columns(tx)
    cu = _standardize_columns(cu)

    # Trim
    for col in tx.columns:
        tx[col] = tx[col].astype(str).str.strip()
    for col in cu.columns:
        cu[col] = cu[col].astype(str).str.strip()

    # Types
    tx["transaction_date"] = pd.to_datetime(tx["transaction_date"], errors="coerce").dt.date
    tx["amount"] = pd.to_numeric(tx["amount"], errors="coerce")
    tx["currency"] = tx["currency"].fillna("BRL").str.upper()

    # Dedup
    tx = tx.drop_duplicates(subset=["transaction_id"], keep="first")
    cu = cu.drop_duplicates(subset=["customer_id"], keep="first")

    # Segment normalization
    cu["segment"] = cu["segment"].fillna("PF").str.upper()

    # Keep only referenced customers (optional)
    referenced = set(tx["customer_id"].dropna().astype(str).tolist())
    cu = cu[cu["customer_id"].astype(str).isin(referenced)]

    # Minimal cols
    tx_cols = ["transaction_id","customer_id","transaction_date","currency","amount","channel","description"]
    cu_cols = ["customer_id","name","segment","city","state"]
    tx = tx[tx_cols]
    cu = cu[cu_cols]

    logger.info(f"Transformed to CLEAN: {len(tx)} transactions, {len(cu)} customers")
    return CleanOutputs(clean_transactions=tx, clean_customers=cu)
