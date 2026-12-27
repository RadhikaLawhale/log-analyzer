"""Parse classic Linux syslog text, classify issues and export JSON."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_LOG = BASE_DIR / "01-dummy-linux-errors.log"

# Classic syslog timestamps do not include a year or time zone.
SYSLOG = re.compile(
    r"^(?P<timestamp>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})"
    r"\s+(?P<hostname>\S+)\s+(?P<process>[^\s:\[]+)"
    r"(?:\[(?P<pid>\d+)\])?:\s*(?P<message>.*)$"
)


def classify(process, message):
    """Assign a likely category; rules are ordered by specificity."""
    msg = message.lower()
    proc = process.lower()
    rules = [
        ("Disk / Filesystem", r"no space left|read-only file system|ext4-fs|i/o error|filesystem|\.mount:|journal has aborted"),
        ("CPU / Memory", r"out of memory|oom_reaper|killed process|memory limit|cpu soft lockup|blocked for more|failed to fork|watchdog timeout"),
        ("Network / DNS", r"dns server|link is down|ip configuration|connection timed out|upstream service timed out"),
        ("Authentication / Security", r"failed password|invalid user|authentication fail|authentication attempts|authenticating user|apparmor|permission denied"),
        ("Application / Database", r"database|innodb|unhandled exception|configuration file|upstream|backup job|package installation"),
        ("System Services", r"\.service|failed to start|failed to restart"),
    ]
    # Give database-related connection and login failures their own category.
    if proc in {"mysql", "mysqld", "postgres", "postgresql"} or "database" in msg:
        return "Application / Database"
    for category, pattern in rules:
        if re.search(pattern, msg):
            return category
    if proc in {"sshd", "sudo"}:
        return "Authentication / Security"
    if proc in {"systemd", "cron"}:
        return "System Services"
    if proc in {"nginx", "apache2", "httpd", "app", "backup"}:
        return "Application / Database"
    return "Other / Unclassified"


def severity(message, category):
    """Infer severity from content; this is not a syslog priority field."""
    msg = message.lower()
    if re.search(r"out of memory|killed process|cpu soft lockup|journal has aborted|read-only file system|no space left|\bfatal\b|\bcritical\b|\bpanic\b", msg):
        return "Critical"
    if re.search(r"\berror\b|fail(?:ed|ure)?\b|denied|refused|timed out|timeout|exited|exhausted|link is down|resource temporarily unavailable|status=\d+/kill", msg):
        return "Error"
    if re.search(r"\bwarn(?:ing)?\b|invalid user|blocked for more|preauth|oom_reaper", msg):
        return "Warning"
    return "Unknown"


def parse_logs(text):
    """Return one dictionary per nonblank, noncomment input line."""
    records = []
    for line_no, raw in enumerate(text.splitlines(), start=1):
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        match = SYSLOG.match(raw)
        if match:
            item = match.groupdict()
            item["pid"] = int(item["pid"]) if item["pid"] else None
            item["category"] = classify(item["process"], item["message"])
            item["severity"] = severity(item["message"], item["category"])
            item["parsed"] = True
        else:
            # Preserve unknown formats instead of silently losing events.
            item = {"timestamp": None, "hostname": None, "process": "unknown",
                    "pid": None, "message": raw, "category": "Other / Unclassified",
                    "severity": severity(raw, "Other / Unclassified"), "parsed": False}
        item.update(line_number=line_no, raw=raw)
        records.append(item)
    return records


def summarize(records):
    return {
        "total": len(records),
        "parsed": sum(r["parsed"] for r in records),
        "unparsed": sum(not r["parsed"] for r in records),
        "categories": dict(Counter(r["category"] for r in records)),
        "severity": dict(Counter(r["severity"] for r in records)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--output", type=Path, default=BASE_DIR / "reports" / "parsed_logs.json")
    args = parser.parse_args()
    records = parse_logs(args.file.read_text(encoding="utf-8-sig", errors="replace"))
    report = {"summary": summarize(records), "records": records}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    print(f"Report saved to: {args.output}")


if __name__ == "__main__":
    main()
