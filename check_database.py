"""Verify SQLite, the actual database path, tables and stored row counts."""
import sqlite3
from database import DB_PATH, init_db, connect, get_counts

def main():
    print("SQLite version:", sqlite3.sqlite_version)
    print("Database file:", DB_PATH)
    init_db()
    with connect() as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        required = {"log_files", "log_entries", "ai_analyses"}
        integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
        violations = c.execute("PRAGMA foreign_key_check").fetchall()
    if integrity != "ok" or not required.issubset(tables) or violations:
        raise RuntimeError("Database integrity or schema verification failed. Back up the file before repairing it.")
    print("Tables:", ", ".join(sorted(tables)))
    print("Integrity:", integrity)
    print("Foreign key violations:", len(violations))
    print("Saved records:", get_counts())
    print("SQLite connection verified.")

if __name__ == "__main__":
    main()
