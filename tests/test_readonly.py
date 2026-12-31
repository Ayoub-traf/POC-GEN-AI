"""Vérifie que la connexion de l'agent ne peut ni écrire, ni lire le disque."""
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "olist.duckdb"


@pytest.fixture
def con():
    connection = duckdb.connect(
        str(DB),
        read_only=True,
        config={"enable_external_access": "false"},
    )
    yield connection
    connection.close()


def test_select_works(con):
    assert con.execute("SELECT COUNT(*) FROM orders").fetchone()[0] > 0


def test_delete_is_refused(con):
    with pytest.raises(duckdb.Error, match="read-only"):
        con.execute("DELETE FROM orders")


def test_read_csv_is_refused(con):
    path = ROOT / "data" / "raw" / "olist_orders_dataset.csv"
    with pytest.raises(duckdb.PermissionException, match="disabled by configuration"):
        con.execute(f"SELECT * FROM read_csv('{path}')")