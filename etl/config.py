import os
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class PostgresConfig:
    host: str
    port: int
    db: str
    user: str
    password: str

@dataclass(frozen=True)
class MongoConfig:
    host: str
    port: int
    user: str
    password: str
    auth_db: str

@dataclass(frozen=True)
class AppConfig:
    base_dir: Path
    data_input_dir: Path
    data_raw_dir: Path
    data_clean_dir: Path
    data_gold_dir: Path
    rates_api_url: str
    pg: PostgresConfig
    mongo: MongoConfig

def load_config() -> AppConfig:
    base_dir = Path(__file__).resolve().parents[1]
    pg = PostgresConfig(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        db=os.getenv("POSTGRES_DB", "de_db"),
        user=os.getenv("POSTGRES_USER", "de_user"),
        password=os.getenv("POSTGRES_PASSWORD", "de_pass"),
    )
    mongo = MongoConfig(
        host=os.getenv("MONGO_HOST", "localhost"),
        port=int(os.getenv("MONGO_PORT", "27017")),
        user=os.getenv("MONGO_USER", "mongo"),
        password=os.getenv("MONGO_PASS", "mongo"),
        auth_db=os.getenv("MONGO_AUTH_DB", "admin"),
    )
    return AppConfig(
        base_dir=base_dir,
        data_input_dir=base_dir / "data" / "input",
        data_raw_dir=base_dir / "data" / "raw",
        data_clean_dir=base_dir / "data" / "clean",
        data_gold_dir=base_dir / "data" / "gold",
        rates_api_url=os.getenv("RATES_API_URL", "https://economia.awesomeapi.com.br/json/last/USD-BRL,EUR-BRL"),
        pg=pg,
        mongo=mongo,
    )
