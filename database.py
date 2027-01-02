"""Local SQLite persistence for parsed Linux logs and AI analysis history."""
import hashlib
import json
import sqlite3
from pathlib import Path
from contextlib import closing, contextmanager

DB_PATH = Path(__file__).resolve().parent / "data" / "log_analyzer.db"


@contextmanager
def connect(db_path=DB_PATH):
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        with conn:
            yield conn


def init_db(db_path=DB_PATH):
    with connect(db_path) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS log_files (
            id INTEGER PRIMARY KEY,
            filename TEXT NOT NULL,
            sha256 TEXT NOT NULL UNIQUE,
            imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS log_entries (
            id INTEGER PRIMARY KEY,
            file_id INTEGER NOT NULL REFERENCES log_files(id),
            line_number INTEGER NOT NULL,
            timestamp TEXT,
            hostname TEXT,
            process TEXT NOT NULL,
            pid INTEGER,
            severity TEXT NOT NULL,
            category TEXT NOT NULL,
            message TEXT NOT NULL,
            raw TEXT NOT NULL,
            parsed INTEGER NOT NULL CHECK(parsed IN (0, 1)),
            UNIQUE(file_id, line_number)
        );
        CREATE TABLE IF NOT EXISTS ai_analyses (
            id INTEGER PRIMARY KEY,
            file_id INTEGER NOT NULL REFERENCES log_files(id),
            selected_lines TEXT NOT NULL,
            model TEXT NOT NULL,
            analysis TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_entries_severity ON log_entries(severity);
        CREATE INDEX IF NOT EXISTS idx_entries_category ON log_entries(category);
        CREATE INDEX IF NOT EXISTS idx_analyses_file ON ai_analyses(file_id);
        """)


def _save_logs(conn, filename, raw, records):
    digest = hashlib.sha256(raw).hexdigest()
    conn.execute("INSERT OR IGNORE INTO log_files(filename, sha256) VALUES (?, ?)",
                 (filename, digest))
    file_id = conn.execute("SELECT id FROM log_files WHERE sha256 = ?", (digest,)).fetchone()["id"]
    before = conn.total_changes
    conn.executemany("""
        INSERT OR IGNORE INTO log_entries
        (file_id, line_number, timestamp, hostname, process, pid,
         severity, category, message, raw, parsed)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, ((file_id, r["line_number"], r["timestamp"], r["hostname"], r["process"],
           r["pid"], r["severity"], r["category"], r["message"], r["raw"],
           int(r["parsed"])) for r in records))
    return file_id, conn.total_changes - before


def save_logs(filename, raw, records, db_path=DB_PATH):
    init_db(db_path)
    with connect(db_path) as conn:
        return _save_logs(conn, filename, raw, records)


def save_analysis(filename, raw, records, selected_lines, model, answer, db_path=DB_PATH):
    """Save the original log file's rows and AI result in one transaction."""
    if not answer.strip() or not selected_lines:
        raise ValueError("Analysis text and selected lines are required.")
    selected_lines = sorted(set(selected_lines))
    if not set(selected_lines).issubset({r["line_number"] for r in records}):
        raise ValueError("An analysis references a missing source line.")
    init_db(db_path)
    with connect(db_path) as conn:
        file_id, _ = _save_logs(conn, filename, raw, records)
        cursor = conn.execute("""
            INSERT INTO ai_analyses(file_id, selected_lines, model, analysis)
            VALUES (?, ?, ?, ?)
        """, (file_id, json.dumps(selected_lines), model, answer))
        return cursor.lastrowid


def get_counts(db_path=DB_PATH):
    init_db(db_path)
    with connect(db_path) as conn:
        row = conn.execute("""
            SELECT (SELECT COUNT(*) FROM log_files) AS files,
                   (SELECT COUNT(*) FROM log_entries) AS logs,
                   (SELECT COUNT(*) FROM ai_analyses) AS analyses
        """).fetchone()
        return dict(row)


def get_files(db_path=DB_PATH):
    init_db(db_path)
    with connect(db_path) as conn:
        return [dict(r) for r in conn.execute("""
            SELECT f.id, f.filename, f.imported_at, COUNT(e.id) AS log_count
            FROM log_files f LEFT JOIN log_entries e ON e.file_id = f.id
            GROUP BY f.id ORDER BY f.id DESC
        """)]


def get_logs(file_id, db_path=DB_PATH, limit=1000):
    init_db(db_path)
    with connect(db_path) as conn:
        return [dict(r) for r in conn.execute("""
            SELECT line_number, timestamp, hostname, process, pid, severity,
                   category, message, raw, parsed
            FROM log_entries WHERE file_id = ? ORDER BY line_number LIMIT ?
        """, (file_id, limit))]


def get_analyses(file_id, db_path=DB_PATH):
    init_db(db_path)
    with connect(db_path) as conn:
        return [dict(r) for r in conn.execute("""
            SELECT id, selected_lines, model, analysis, created_at
            FROM ai_analyses WHERE file_id = ? ORDER BY id DESC LIMIT 100
        """, (file_id,))]


if __name__ == "__main__":
    init_db()
    print(f"SQLite database ready: {DB_PATH}")
    print(get_counts())
