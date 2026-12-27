"""Streamlit dashboard for local Linux log analysis."""
import hashlib
import json
from html import escape
from pathlib import Path

import streamlit as st

from ai_analyzer import DEFAULT_MODEL, MAX_LOGS, analyze_logs
from log_parser import DEFAULT_LOG, parse_logs, summarize


def html(content):
    st.html(content)


st.set_page_config(page_title="Logscope | Linux log analyzer", page_icon="📊", layout="wide")
styles = Path(__file__).with_name("dashboard.css").read_text(encoding="utf-8-sig")
html(f"<style>{styles}</style>")
html("""
<div class="hero">
<div class="eyebrow">LOGSCOPE &nbsp; / &nbsp; LOCAL WORKSPACE</div>
<h1>Linux log analyzer</h1>
<p>Find errors, inspect events and ask your local AI for an explanation.</p>
<svg viewBox="0 0 400 150" preserveAspectRatio="none" aria-hidden="true">
<defs><pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#ffffff" opacity=".18"/></pattern></defs>
<rect width="400" height="150" fill="url(#dots)"/>
<path d="M0 95 L46 95 65 75 90 110 120 42 148 107 169 82 213 82 237 25 261 117 285 65 305 86 400 86" stroke="#776fee" stroke-width="3" fill="none"/>
<path d="M0 82 H85 L108 68 128 97 151 79 188 79 210 38 233 115 257 70 276 81 H400" stroke="#72e5cd" stroke-width="3" fill="none"/>
<circle cx="210" cy="38" r="5" fill="#72e5cd"/></svg></div>
""")
uploaded = st.file_uploader("Upload a Linux log", type=["log", "txt"],
                            label_visibility="collapsed", help="Classic syslog text up to 5 MB")
if uploaded is not None:
    if uploaded.size > 5 * 1024 * 1024:
        st.error("Choose a file smaller than 5 MB for this local demo.")
        st.stop()
    source = uploaded.name
    raw = uploaded.getvalue()
elif DEFAULT_LOG.exists():
    source = DEFAULT_LOG.name
    raw = DEFAULT_LOG.read_bytes()
else:
    st.info("Upload a log file to start.")
    st.stop()

records = parse_logs(raw.decode("utf-8-sig", errors="replace"))
if not records:
    st.warning("No log entries found.")
    st.stop()

file_key = hashlib.sha256(raw).hexdigest()
summary = summarize(records)

kind = "Uploaded file" if uploaded is not None else "Sample data"
html(f'<div class="source"><span class="tag live">{kind}</span> &nbsp; {escape(source)}'
     ' &nbsp; · &nbsp; Upload a .log or .txt file up to 5 MB to replace it.</div>')
metrics = [("Total events", len(records)), *[(s, summary["severity"].get(s, 0))
           for s in ("Critical", "Error", "Warning")], ("Categories", len(summary["categories"]))]
for col, (label, value) in zip(st.columns(len(metrics)), metrics):
    with col.container(key="summary_" + label.lower().replace(" ", "_")):
        st.metric(label, value)
if summary["unparsed"]:
    st.warning(f'{summary["unparsed"]} entries had an unfamiliar format. Their original text is preserved.')

main, side = st.columns([1.8, 1], gap="medium")
with main, st.container(key="panel_events"):
    st.subheader("Log explorer")
    st.caption("Python estimates severity and category from the message. Check the original text below.")
    left, right = st.columns(2)
    category = left.selectbox("Category", ["All"] + sorted(summary["categories"]), key="cat_"+file_key)
    level = right.selectbox("Severity", ["All"] + sorted(summary["severity"]), key="sev_"+file_key)
    query = st.text_input("Search logs", placeholder="Search by message, host or process", key="find_"+file_key)
    filtered = [
        r for r in records
        if (category == "All" or r["category"] == category)
        and (level == "All" or r["severity"] == level)
        and query.lower() in r["raw"].lower()
    ]
    pages = (len(filtered) + 9) // 10
    page = st.selectbox("Page", range(1, pages+1), format_func=lambda n: f"{n} of {pages}",
                        key=f"page_{file_key}_{category}_{level}_{query}") if pages > 1 else 1
    start = (page - 1) * 10
    visible = filtered[start:start+10]
    if not visible:
        st.info("No matching events. Clear the search or choose All in both filters.")
    else:
        st.caption(f"Showing {start+1}–{start+len(visible)} of {len(filtered)} matches")
    rows = []
    for r in visible:
        severity = escape(r["severity"])
        rows.append(
            f'<div class="event"><small>#{r["line_number"]}</small>'
            f'<div><span class="tag {severity}">{severity}</span></div>'
            f'<div><b>{escape(r["category"])}</b>'
            f'<div class="raw">{escape(r["raw"])}</div></div></div>'
        )
    if rows:
        html("".join(rows))

with side, st.container(key="panel_ai"):
    st.subheader("AI troubleshooting")
    st.caption(f"Choose 1–{MAX_LOGS} matching events by line number. Ollama analyzes your selection locally.")
    model = DEFAULT_MODEL
    by_line = {r["line_number"]: r for r in filtered}
    selected = st.multiselect(
        "Log entries to analyze", options=list(by_line), max_selections=MAX_LOGS,
        format_func=lambda n: f'Line {n} · {by_line[n]["process"]} · {by_line[n]["message"][:100]}',
        key="selection_" + file_key + "_" + hashlib.sha256(repr(list(by_line)).encode()).hexdigest()[:12],
    )
    analysis_key = (file_key, tuple(selected), model.strip())
    if st.button("Analyze selected logs", type="primary", disabled=not selected or not model.strip()):
        st.session_state.pop("ai_result", None)
        with st.spinner("Analyzing with the local AI model..."):
            try:
                answer = analyze_logs([by_line[n] for n in selected], model.strip())
                st.session_state["ai_result"] = (analysis_key, answer)
            except (RuntimeError, ValueError) as exc:
                st.error(str(exc))

    answer = None
    saved = st.session_state.get("ai_result")
    if saved and saved[0] == analysis_key:
        answer = saved[1]
        st.markdown(answer)
        st.info("AI output is advisory. Verify root causes and commands before making server changes.")


    elif not selected:
        st.caption("Select a line above to enable analysis.")
    st.caption(f"Local model · {model}")

with side, st.container(key="panel_summary"):
    st.subheader("Events by category")
    st.caption("All events in this file")
    for name, count in sorted(summary["categories"].items(), key=lambda item: -item[1]):
        html(f'<div class="dist"><span>{escape(name)}</span><b>{count}</b></div>'
             f'<div class="track"><div style="width:{100*count/len(records):.2f}%"></div></div>')

with side, st.container(key="panel_export"):
    st.subheader("Export report")
    st.caption("Includes every event in the file, the summary and any AI result shown above.")
    report = {"source": source, "summary": summary, "records": records,
              "ai_analysis": {"model": model.strip(), "lines": selected, "text": answer} if answer else None}
    st.download_button(
        "Download JSON report", data=json.dumps(report, indent=2, ensure_ascii=False),
        file_name="analysis_report.json", mime="application/json",
    )

