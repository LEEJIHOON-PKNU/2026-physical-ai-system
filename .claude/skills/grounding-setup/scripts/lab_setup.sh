#!/usr/bin/env bash
# 랩 스테이션(hub/) + 학습(ml/) 가상환경, 인증서.   bash scripts/lab_setup.sh
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
set -e
PY=python3; have python3 || PY=python
$PY -c 'import sys;sys.exit(0 if sys.version_info>=(3,11) else 1)' || { fail "python 3.11+ 필요 (https://python.org)"; exit 1; }
mkvenv() { # dir, extra pip args...
  local d="$1"; shift
  if [ ! -x "$d/.venv/bin/python" ]; then
    if have uv; then (cd "$d" && uv venv --python 3.12 .venv >/dev/null 2>&1 || uv venv .venv >/dev/null); else (cd "$d" && $PY -m venv .venv); fi
  fi
  if have uv; then (cd "$d" && uv pip install --python .venv/bin/python -q "$@"); else (cd "$d" && .venv/bin/python -m pip install -q "$@"); fi
}
step "hub/.venv (collector · API · collection page)"
mkvenv "$REPO/hub" -e .
ok "hub ok: $("$REPO/hub/.venv/bin/python" -c 'import fastapi,uvicorn,numpy,sklearn,segno;print("fastapi",fastapi.__version__)')"
step "ml/.venv (training; ultralytics is only needed for the webcam labeller)"
if [ -f "$REPO/ml/pyproject.toml" ]; then mkvenv "$REPO/ml" -e .; else mkvenv "$REPO/ml" numpy scipy scikit-learn opencv-python-headless httpx; fi
ok "ml ok: $("$REPO/ml/.venv/bin/python" -c 'import sklearn,numpy;print("sklearn",sklearn.__version__)')"
step "TLS certificate for the phone camera page"
"$REPO/hub/.venv/bin/python" -c "
import sys; sys.path.insert(0,'$REPO/hub')
from gsense.certs import ensure_cert; from gsense.collector import local_ip
c,k = ensure_cert('$REPO/hub/certs', [local_ip()]); print('  cert', c)"
report "랩 스테이션 환경" ok "hub/.venv, ml/.venv, 인증서 준비 완료"
step "done → 실행: cd $REPO/hub && ./start_lab.sh   (또는 docker compose up --build)"
