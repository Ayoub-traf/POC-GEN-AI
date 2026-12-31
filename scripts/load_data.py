"""Construit data/olist.duckdb à partir des CSV de data/raw/."""
import csv
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "olist.duckdb"

# table -> fichier CSV
TABLES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

# Types imposés, même si la détection automatique tombe juste aujourd'hui
TYPES = {
    "customers": {"customer_zip_code_prefix": "VARCHAR"},
    "geolocation": {"geolocation_zip_code_prefix": "VARCHAR"},
    "sellers": {"seller_zip_code_prefix": "VARCHAR"},
    "order_items": {"price": "DECIMAL(10,2)", "freight_value": "DECIMAL(10,2)"},
    "payments": {"payment_value": "DECIMAL(10,2)"},
    "orders": {
        "order_purchase_timestamp": "TIMESTAMP",
        "order_approved_at": "TIMESTAMP",
        "order_delivered_carrier_date": "TIMESTAMP",
        "order_delivered_customer_date": "TIMESTAMP",
        "order_estimated_delivery_date": "TIMESTAMP",
    },
}


def count_csv_rows(path: Path) -> int:
    """Compte les lignes avec un autre lecteur que DuckDB, sans l'en-tête."""
    with path.open(encoding="utf-8", newline="") as f:
        return sum(1 for _ in csv.reader(f)) - 1


def main() -> None:
    missing = [name for name in TABLES.values() if not (RAW / name).exists()]
    if missing:
        raise SystemExit(f"CSV manquants dans {RAW} : {', '.join(missing)}")

    with duckdb.connect(str(DB)) as con:
        for table, filename in TABLES.items():
            path = RAW / filename
            rel = con.read_csv(str(path), header=True, dtype=TYPES.get(table))
            con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM rel")

            loaded = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            expected = count_csv_rows(path)
            if loaded != expected:
                raise SystemExit(f"{table} : {loaded} lignes, {expected} attendues")
            print(f"{table:<22}{loaded:>10} lignes OK")


if __name__ == "__main__":
    main()