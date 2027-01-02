# Local AI Linux Log Analyzer

A beginner-friendly Windows project. The parser and dashboard work without Ollama; AI analysis requires a downloaded local model. No cloud account is required.

## Files

- `01-dummy-linux-errors.log`: original sample (50 synthetic log entries).
- `log_parser.py`: parse classic syslog, classify and save structured JSON.
- `ai_analyzer.py`: call Ollama's local HTTP API for selected entries.
- `app.py`: Streamlit dashboard, filters, AI button and report download.
- `requirements.txt`: external Python dependency.
- `test_analyzer.py`: parser and mocked Ollama tests.

## Start on Windows

1. Extract the ZIP and open its folder in VS Code.
2. In the VS Code PowerShell terminal, run:

       python --version
       python -m venv .venv
       .\.venv\Scripts\python.exe -m pip install -r requirements.txt
       .\.venv\Scripts\python.exe log_parser.py
       .\.venv\Scripts\python.exe -m unittest -v

   If `python` is unavailable, try `py -3` to create the virtual environment.
   The parser should print 50 total, 50 parsed, 0 unparsed and save reports/parsed_logs.json.
3. Install Ollama for Windows from https://ollama.com/download and start it.
   In a separate terminal, run:

       ollama pull llama3.2:1b
       ollama list

   The initial dependency/model downloads require internet. The small model is a starting point for an 8 GB RAM laptop. Close heavy apps if inference is slow. Do not expose the Ollama port to the network.
4. In the project terminal, run:

       .\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1

5. The browser should open the dashboard (usually http://localhost:8501). The dummy log is loaded automatically. Upload another file if desired, filter entries, select up to eight logs, click Analyze selected logs, and download the JSON report.

## Important limitations

This prototype supports one-event-per-line classic syslog text, NOT binary journald files. Convert journal entries to plain text first. Severity and categories are heuristic; a log does not prove a root cause. Unrecognized formats are retained as unparsed. AI analyzes selected entries only (up to eight; each message is limited to 800 characters). Real logs can contain passwords or personal data; sanitize before sharing. Model output may be incorrect; no commands are executed automatically.

## SQLite database enhancement

SQLite is included in Python, so no database server or extra Python package is needed.
Run `python database.py` to create `data/log_analyzer.db`, or simply start the app.
Use `Save logs to database` to store an input file and its parsed rows. A SHA-256
fingerprint prevents duplicate imports of identical files (even under a different filename).
Use `Save AI analysis to database` after generating an Ollama response to persist it
along with the source logs and selected line numbers. Each save of an AI response creates
a historical analysis record. Open Database history in the sidebar to review past logs and
analyses, including after the app restarts. Only explicitly saved data persists.

Database tables: log_files (file metadata), log_entries (parsed log events),
ai_analyses (AI output and associated source lines). Dates in the database are in UTC.
Review real server logs for sensitive information before saving. This local database is
not encrypted by default; keep it private. Back it up only when the app has stopped.

To inspect it with Python from your project directory:

    python -c "import sqlite3; c=sqlite3.connect('data/log_analyzer.db'); print(c.execute('SELECT severity, COUNT(*) FROM log_entries GROUP BY severity').fetchall()); c.close()"

Run all unit tests with `python -m unittest -v`.
