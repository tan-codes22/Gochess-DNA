"""Simple on-disk report store (JSON files) powering Save + Coach Dashboard.

Reports are written to ./reports/<id>.json. No database needed; good enough for
a single-coach local deployment and easy to swap for a real DB later.
"""

from __future__ import annotations

import json
import os
import time
import uuid

REPORTS_DIR = os.environ.get("GOCHESS_REPORTS_DIR",
                             os.path.join(os.getcwd(), "reports"))


def _ensure() -> None:
    os.makedirs(REPORTS_DIR, exist_ok=True)


def save_report(results: dict) -> str:
    _ensure()
    rid = uuid.uuid4().hex[:10]
    record = dict(results)
    record["_id"] = rid
    record["_saved_at"] = time.time()
    with open(os.path.join(REPORTS_DIR, rid + ".json"), "w") as f:
        json.dump(record, f, default=float)
    return rid


def load_report(rid: str) -> dict | None:
    path = os.path.join(REPORTS_DIR, _safe(rid) + ".json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def list_reports() -> list[dict]:
    _ensure()
    out = []
    for fn in os.listdir(REPORTS_DIR):
        if not fn.endswith(".json"):
            continue
        try:
            with open(os.path.join(REPORTS_DIR, fn)) as f:
                d = json.load(f)
        except Exception:
            continue
        out.append({
            "id": d.get("_id", fn[:-5]),
            "player": d.get("player", "Unknown"),
            "estimate": (d.get("current_strength") or {}).get("estimate"),
            "ceiling": (d.get("potential_model") or {}).get("potential_ceiling"),
            "velocity": (d.get("features") or {}).get("improvement_velocity_elo_per_month"),
            "source": d.get("data_source"),
            "saved_at": d.get("_saved_at", 0),
        })
    out.sort(key=lambda r: r["saved_at"], reverse=True)
    return out


def _safe(rid: str) -> str:
    return "".join(c for c in rid if c.isalnum())


# --------------------------------------------------------------------------
# Form submissions (coaching requests, tutor applications, contact messages).
# Appended as JSONL so a coach can review every lead; survives restarts.
# --------------------------------------------------------------------------
LEADS_DIR = os.environ.get("GOCHESS_LEADS_DIR", os.path.join(os.getcwd(), "leads"))


def save_lead(kind: str, data: dict) -> str:
    os.makedirs(LEADS_DIR, exist_ok=True)
    lid = uuid.uuid4().hex[:10]
    record = {"_id": lid, "_kind": kind, "_at": time.time(), **data}
    with open(os.path.join(LEADS_DIR, f"{_safe(kind)}.jsonl"), "a") as f:
        f.write(json.dumps(record) + "\n")
    return lid


def list_leads(kind: str | None = None) -> list[dict]:
    if not os.path.isdir(LEADS_DIR):
        return []
    out = []
    for fn in os.listdir(LEADS_DIR):
        if not fn.endswith(".jsonl"):
            continue
        if kind and fn != f"{_safe(kind)}.jsonl":
            continue
        with open(os.path.join(LEADS_DIR, fn)) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except Exception:
                        pass
    out.sort(key=lambda r: r.get("_at", 0), reverse=True)
    return out
