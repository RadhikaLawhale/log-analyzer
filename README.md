<<<<<<< HEAD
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
=======
<div align="center">

# Logscope

**Explore Linux logs and get local AI explanations for the events you choose.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-Local_AI-172743)
![Model](https://img.shields.io/badge/Llama_3.2-1B-6554C0)

[Quick start](#quick-start) · [Try the demo](#try-the-demo) · [Architecture](#architecture) · [Testing](#testing)

</div>

Logscope turns a classic Linux syslog file into a searchable dashboard. Filter by severity or category, inspect the original message, then ask a local language model what to check next. **You can explore the sample without installing Ollama.**

## Try the demo

The included [synthetic log](01-dummy-linux-errors.log) loads automatically when you open the dashboard.

| Total events | 🔴 Critical | 🟠 Error | 🟢 Warning | Categories |
|:---:|:---:|:---:|:---:|:---:|
| **50** | **8** | **38** | **4** | **6** |

1. Search for `no space left` in **Log explorer**.
2. Find line **32**. The parser labels the failed write **Critical** under **Disk / Filesystem**.
3. With Ollama running, select line 32 under **AI troubleshooting** and click **Analyze selected logs**.
4. Compare the explanation with the evidence. The log reports a failed write. It doesn't establish which filesystem filled up.

> [!IMPORTANT]
> The JSON download contains **all records**, including rows hidden by filters. Review the report for sensitive information before sharing it.

## Quick start

Tested with Python 3.12 on Windows. Install Git and Python first. The local Python runtime and model weights are excluded from this repository.

```powershell
git clone https://github.com/RadhikaLawhale/log-analyzer.git
cd log-analyzer
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open [the dashboard](http://127.0.0.1:8501). To use your own data, upload a classic syslog text file with a `.log` or `.txt` extension, up to 5 MB.

<details>
<summary><b>Linux or macOS setup after cloning</b></summary>

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1
```

</details>

### Enable local AI

Install [Ollama](https://ollama.com/download) and start it. In a second terminal, run the following commands.

```shell
ollama pull llama3.2:1b
ollama list
```

If the service isn't already running, start it with `ollama serve` in a separate terminal. Keep it on localhost. No cloud API key is required.

> [!NOTE]
> `Start-Analyzer.cmd` is a convenience launcher for the original Windows installation with a project-local `.runtime` folder. On a fresh clone, use the commands above.

## Architecture

```mermaid
flowchart LR
    A[Syslog file] --> B[Python parser]
    B --> C[Streamlit dashboard]
    C --> D[JSON report]
    C -->|Selected events| E[Python API client]
    E -->|Local HTTP| F[Ollama · Llama 3.2]
    F -->|Explanation| C
```

| Component | Responsibility |
|---|---|
| [Dashboard](app.py) | Uploads, filters, pagination, AI selection and export |
| [Parser](log_parser.py) | Regular expressions, ordered classification rules and event counts |
| [AI client](ai_analyzer.py) | Sends up to eight selected events to Ollama and validates the reply |
| [Styles](dashboard.css) | Layout, summary cards and severity labels |
| [Tests](test_analyzer.py) | Parser behavior, request construction and selection limits |

## Testing

From the project directory in PowerShell, run the tests and optionally generate a standalone sample report.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe log_parser.py
```

The four automated tests use a mock for the AI request. The standalone parser writes `reports/parsed_logs.json`. Use the line 32 demo to verify live model inference separately.

## Scope and limits

- The app reads uploaded snapshots. It does not monitor a machine or run suggested commands.
- Unrecognized lines are retained as unparsed. Convert binary journal files to text before uploading.
- Each selected message is limited to 800 characters for inference. Review the original evidence before acting on a suggestion.
- Severity labels are rule-based estimates. Sample parsing coverage does not measure diagnostic accuracy.

**Further reading** · Download and open the [architecture guide](Logscope-Architecture.html) or the [one-page project report](Logscope-Report.html) in a browser.
>>>>>>> f9bcd6e96ecccfb2b057522c7f035a83817dc655
