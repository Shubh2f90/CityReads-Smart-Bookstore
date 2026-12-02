import sqlite3

from app.database import init_db


def test_init_db_adds_status_column_to_old_orders_table(tmp_path):
    db_file = tmp_path / "old.db"
    conn = sqlite3.connect(db_file)
    conn.execute(
        "CREATE TABLE orders (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL, "
        "total REAL NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    conn.execute("INSERT INTO orders (customer_id, total) VALUES (1, 9.5)")
    conn.commit()
    conn.close()

    init_db(db_file)

    conn = sqlite3.connect(db_file)
    row = conn.execute("SELECT status FROM orders").fetchone()
    conn.close()
    assert row[0] == "placed"
