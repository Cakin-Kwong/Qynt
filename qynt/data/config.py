"""Data pipeline configuration — plain constants with env var overrides."""

import os

# Database connection
DB_HOST = os.environ.get("QYNT_DB_HOST", "localhost")
DB_PORT = int(os.environ.get("QYNT_DB_PORT", "5432"))
DB_NAME = os.environ.get("QYNT_DB_NAME", "qynt")
DB_USER = os.environ.get("QYNT_DB_USER", "qynt")
DB_PASSWORD = os.environ.get("QYNT_DB_PASSWORD", "qynt")

DB_URL = os.environ.get(
    "QYNT_DB_URL",
    f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
)

# AKShare settings
AKSHARE_RATE_LIMIT = float(os.environ.get("QYNT_RATE_LIMIT", "0.5"))  # seconds between requests
AKSHARE_MAX_RETRIES = int(os.environ.get("QYNT_MAX_RETRIES", "3"))
AKSHARE_RETRY_BACKOFF = 2.0  # exponential backoff multiplier

# A-share market rules
PRICE_LIMIT_MAIN = 0.10      # ±10% for main board
PRICE_LIMIT_CHINEXT = 0.20   # ±20% for ChiNext (创业板)
PRICE_LIMIT_STAR = 0.20      # ±20% for STAR (科创板)
PRICE_LIMIT_BSE = 0.30       # ±30% for BSE (北交所)
PRICE_LIMIT_TOLERANCE = 0.005  # 0.5% tolerance for rounding

# TimescaleDB settings
CHUNK_INTERVAL = "1 month"
COMPRESSION_AFTER = "30 days"

# Pipeline settings
BATCH_COMMIT_SIZE = 100  # commit to DB every N symbols
