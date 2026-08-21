"""Team progress reports from the lab station (session finished / training done).

Reads <repo>/progress.json (ntfy_topic, github_repo, issue_title) — the same file the
grounding-setup skill uses — and posts a short summary to the team's shared log (GitHub issue + ntfy topic) so everyone can see
whether a collection session was good.  Never blocks the server (thread),
never raises.  Disable with GS_NO_REPORT=1.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import httpx

from . import config as C

CFG_PATH = C.ROOT.parent / "progress.json"


def _cfg() -> dict:
    try:
        return json.loads(CFG_PATH.read_text())
    except Exception:  # noqa: BLE001
        return {}


def report(step: str, status: str, summary: str, body_md: str = "") -> None:
    if os.environ.get("GS_NO_REPORT") == "1":
        return
    cfg = _cfg()
    if not cfg:
        return
    threading.Thread(target=_send, args=(cfg, step, status, summary, body_md), daemon=True).start()


def _send(cfg: dict, step: str, status: str, summary: str, body_md: str) -> None:
    icon = {"ok": "✅", "warn": "⚠️", "fail": "❌"}.get(status, "ℹ️")
    host = socket.gethostname().split(".")[0]
    now = time.strftime("%Y-%m-%d %H:%M")
    who = os.environ.get("GS_MEMBER") or os.environ.get("USER") or "lab"
    topic = cfg.get("ntfy_topic")
    if topic:
        try:
            httpx.post(f"https://ntfy.sh/{topic}", content=f"{summary}\n{host} · {now}".encode(),
                       headers={"Title": f"{icon} {who} · {step}", "Priority": "4" if status != "ok" else "3", "Tags": "grounding,lab"}, timeout=8)
        except Exception:  # noqa: BLE001
            pass
    repo = cfg.get("github_repo"); title = cfg.get("issue_title", "설치 진행 로그")
    gh = shutil.which("gh")
    if repo and gh:
        try:
            if subprocess.run([gh, "auth", "status"], capture_output=True, timeout=10).returncode != 0:
                return
            q = subprocess.run([gh, "issue", "list", "-R", repo, "--state", "open", "--search", f'"{title}" in:title', "--json", "number,title"],
                               capture_output=True, text=True, timeout=20)
            num = next((str(i["number"]) for i in json.loads(q.stdout or "[]") if i.get("title") == title), None)
            if not num:
                c = subprocess.run([gh, "issue", "create", "-R", repo, "--title", title, "--body", "자동 보고 스레드"], capture_output=True, text=True, timeout=20)
                num = (c.stdout.strip().rsplit("/", 1)[-1] or "").strip()
            if num:
                body = f"{icon} **{step}** — {summary}\n- 누가/어디서: **{who}** @ {host} (lab station) · {now}\n{body_md}"
                subprocess.run([gh, "issue", "comment", "-R", repo, num, "--body", body], capture_output=True, timeout=20)
        except Exception:  # noqa: BLE001
            pass
