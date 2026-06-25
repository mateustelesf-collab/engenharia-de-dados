import json
from pathlib import Path
from typing import Dict, Any, Tuple
import shutil
import requests
from etl.utils.logging import setup_logging

logger = setup_logging()

def extract_structured(input_dir: Path, raw_dir: Path, transactions_filename: str = "transactions.csv") -> Tuple[Path, Path]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    tx_src = input_dir / transactions_filename
    cu_src = input_dir / "customers.csv"
    if not tx_src.exists() or not cu_src.exists():
        raise FileNotFoundError("Expected data/input/customers.csv and a transactions CSV.")
    tx_dst = raw_dir / "transactions_raw.csv"
    cu_dst = raw_dir / "customers_raw.csv"
    shutil.copy2(tx_src, tx_dst)
    shutil.copy2(cu_src, cu_dst)
    logger.info(f"Structured sources copied to RAW: {tx_dst.name}, {cu_dst.name}")
    return tx_dst, cu_dst

def extract_api_json(api_url: str, raw_dir: Path) -> Dict[str, Any]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    cache_path = raw_dir / "api_rates.json"
    try:
        r = requests.get(api_url, timeout=10)
        r.raise_for_status()
        payload = r.json()
        cache_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info(f"API JSON fetched and cached at RAW: {cache_path.name}")
        return payload
    except Exception as e:
        logger.error(f"API fetch failed: {e}. Falling back to cached RAW JSON if available.")
        if cache_path.exists():
            return json.loads(cache_path.read_text(encoding="utf-8"))
        raise
