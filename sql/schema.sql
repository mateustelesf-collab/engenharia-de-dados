-- Schemas
CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

-- Bronze (raw)
CREATE TABLE IF NOT EXISTS bronze.raw_transactions (
  transaction_id TEXT NOT NULL,
  customer_id TEXT,
  transaction_date TEXT,
  currency TEXT,
  amount TEXT,
  channel TEXT,
  description TEXT,
  ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  source_file TEXT NOT NULL,
  PRIMARY KEY (transaction_id, source_file)
);

CREATE TABLE IF NOT EXISTS bronze.raw_customers (
  customer_id TEXT NOT NULL,
  name TEXT,
  segment TEXT,
  city TEXT,
  state TEXT,
  ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  source_file TEXT NOT NULL,
  PRIMARY KEY (customer_id, source_file)
);

-- Silver (clean)
CREATE TABLE IF NOT EXISTS silver.clean_transactions (
  transaction_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL,
  transaction_date DATE NOT NULL,
  currency TEXT NOT NULL,
  amount NUMERIC(14,2) NOT NULL,
  channel TEXT,
  description TEXT,
  loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS silver.clean_customers (
  customer_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  segment TEXT NOT NULL,
  city TEXT,
  state TEXT,
  loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Gold (dimensional)
CREATE TABLE IF NOT EXISTS gold.dim_customer (
  customer_key BIGSERIAL PRIMARY KEY,
  customer_id TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  segment TEXT NOT NULL,
  city TEXT,
  state TEXT
);

CREATE TABLE IF NOT EXISTS gold.dim_time (
  time_key INT PRIMARY KEY, -- yyyymmdd
  date DATE UNIQUE NOT NULL,
  year INT NOT NULL,
  month INT NOT NULL,
  day INT NOT NULL,
  dow INT NOT NULL
);

CREATE TABLE IF NOT EXISTS gold.fact_transaction (
  transaction_id TEXT PRIMARY KEY,
  customer_key BIGINT NOT NULL REFERENCES gold.dim_customer(customer_key),
  time_key INT NOT NULL REFERENCES gold.dim_time(time_key),
  currency TEXT NOT NULL,
  amount NUMERIC(14,2) NOT NULL,
  channel TEXT,
  description TEXT
);

-- Useful indexes
CREATE INDEX IF NOT EXISTS ix_silver_clean_tx_date ON silver.clean_transactions(transaction_date);
CREATE INDEX IF NOT EXISTS ix_gold_fact_customer ON gold.fact_transaction(customer_key);
CREATE INDEX IF NOT EXISTS ix_gold_fact_time ON gold.fact_transaction(time_key);
