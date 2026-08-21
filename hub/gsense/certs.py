"""Self-signed TLS certificate for the lab station.

Phones only hand the camera to pages served over HTTPS (or localhost), so the
collection page must be served with TLS even on the LAN.  A self-signed cert
is enough: the browser shows a warning once, the user taps "continue".
"""
from __future__ import annotations

import datetime as dt
import ipaddress
import socket
from pathlib import Path


def ensure_cert(cert_dir: Path, hostnames: list[str] | None = None) -> tuple[Path, Path]:
    cert_dir = Path(cert_dir); cert_dir.mkdir(parents=True, exist_ok=True)
    crt, key = cert_dir / "lab.crt", cert_dir / "lab.key"
    if crt.exists() and key.exists():
        return crt, key
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "groundingsense-lab"),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Team Grounding")])
    sans: list[x509.GeneralName] = [x509.DNSName("localhost"), x509.DNSName("groundingsense-lab.local")]
    for h in (hostnames or []):
        try:
            sans.append(x509.IPAddress(ipaddress.ip_address(h)))
        except ValueError:
            sans.append(x509.DNSName(h))
    try:
        sans.append(x509.DNSName(socket.gethostname()))
    except Exception:  # noqa: BLE001
        pass
    now = dt.datetime.now(dt.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - dt.timedelta(days=1))
            .not_valid_after(now + dt.timedelta(days=825))
            .add_extension(x509.SubjectAlternativeName(sans), critical=False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .sign(k, hashes.SHA256()))
    key.write_bytes(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))
    crt.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return crt, key


def qr_svg(data: str, scale: int = 6) -> str:
    """SVG string of a QR code for `data` (segno), or an empty string if segno is missing."""
    try:
        import segno
    except ImportError:
        return ""
    import io
    buf = io.BytesIO()
    segno.make(data, error="m").save(buf, kind="svg", scale=scale, border=2, dark="#17211E", light=None, xmldecl=False, svgns=True)
    return buf.getvalue().decode()


def qr_terminal(data: str) -> str:
    try:
        import segno
    except ImportError:
        return data
    import io
    out = io.StringIO()
    segno.make(data, error="m").terminal(out=out, compact=True, border=1)
    return out.getvalue()
