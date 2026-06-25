import psycopg2
from psycopg2.extensions import connection as PGConn
from pymongo import MongoClient
from etl.config import PostgresConfig, MongoConfig

def pg_connect(cfg: PostgresConfig) -> PGConn:
    return psycopg2.connect(
        host=cfg.host,
        port=cfg.port,
        dbname=cfg.db,
        user=cfg.user,
        password=cfg.password,
    )

def mongo_connect(cfg: MongoConfig) -> MongoClient:
    uri = f"mongodb://{cfg.user}:{cfg.password}@{cfg.host}:{cfg.port}/{cfg.auth_db}"
    return MongoClient(uri)
