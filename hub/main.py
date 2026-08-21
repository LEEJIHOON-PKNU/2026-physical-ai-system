"""Run the lab station:  .venv/bin/python main.py

    UDP  :5005   raw CSI / radar / vitals from the nodes
    HTTP :8000   API + dashboard + collection page (laptop)
    HTTPS:8443   same, with a self-signed certificate -> phones can open the camera
                 (browsers only allow getUserMedia on https / localhost)

Environment overrides: GS_API_PORT, GS_HTTPS_PORT (0 = off), GS_UDP_PORT, GS_DATA_DIR,
GS_DB_PATH, GS_MQTT=0, GS_ADVERTISE_IP, GS_CERT_DIR.
"""
from __future__ import annotations

import asyncio
import sys

import uvicorn

from gsense import config as C
from gsense.certs import ensure_cert, qr_terminal
from gsense.collector import local_ip


async def serve() -> None:
    ip = C.HUB_ADVERTISE_IP or local_ip()
    servers = [uvicorn.Server(uvicorn.Config("gsense.api:app", host=C.API_HOST, port=C.API_PORT, log_level="info", lifespan="on"))]
    https_url = ""
    if C.HTTPS_PORT:
        crt, key = ensure_cert(C.CERT_DIR, [ip])
        servers.append(uvicorn.Server(uvicorn.Config("gsense.api:app", host=C.API_HOST, port=C.HTTPS_PORT, log_level="warning",
                                                     ssl_certfile=str(crt), ssl_keyfile=str(key), lifespan="off")))
        https_url = f"https://{ip}:{C.HTTPS_PORT}/collect"
    print("=" * 64)
    print(f"  GroundingSense lab station")
    print(f"  dashboard / API : http://{ip}:{C.API_PORT}/")
    if https_url:
        print(f"  collection page : {https_url}   (phone camera; accept the certificate warning once)")
        print(qr_terminal(https_url))
    print("=" * 64, flush=True)
    # Only the first server runs the app lifespan (hub start/stop); both share the same app object.
    await asyncio.gather(*(s.serve() for s in servers))


if __name__ == "__main__":
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        sys.exit(0)
