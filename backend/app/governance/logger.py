import logging
import json
import os
from datetime import datetime
from pathlib import Path

LOG_DIR = Path(os.getenv("LOG_DIR", "/app/logs"))
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "app.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def audit_log(session_id: str, action: str, details: dict) -> None:
    entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "session_id": session_id,
        "action": action,
        "details": details,
    }
    audit_file = LOG_DIR / "audit.jsonl"
    with open(audit_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_audit_logs(limit: int = 50) -> list[dict]:
    audit_file = LOG_DIR / "audit.jsonl"
    if not audit_file.exists():
        return []
    lines = audit_file.read_text(encoding="utf-8").strip().split("\n")
    logs = []
    for line in lines:
        if line.strip():
            try:
                logs.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return list(reversed(logs[-limit:]))
