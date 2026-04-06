import os
import ssl
import shutil
import tempfile
import datetime
from pathlib import Path

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa


class TLSManager:
    def __init__(self):
        self._temp_dir: str | None = None
        self._cert_path: str | None = None
        self._key_path: str | None = None

    @property
    def cert_path(self) -> str | None:
        return self._cert_path

    @property
    def key_path(self) -> str | None:
        return self._key_path

    def generate(self, lan_ip: str) -> tuple[str, str]:
        self.cleanup()
        self._temp_dir = tempfile.mkdtemp(prefix="lan_rd_tls_")

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, f"LAN Remote Desktop ({lan_ip})"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "LAN Remote Desktop"),
        ])

        now = datetime.datetime.now(datetime.timezone.utc)
        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now)
            .not_valid_after(now + datetime.timedelta(hours=24))
            .add_extension(
                x509.SubjectAlternativeName([
                    x509.IPAddress(ipaddress_from_string(lan_ip)),
                    x509.DNSName("localhost"),
                ]),
                critical=False,
            )
            .sign(key, hashes.SHA256())
        )

        self._cert_path = os.path.join(self._temp_dir, "cert.pem")
        self._key_path = os.path.join(self._temp_dir, "key.pem")

        with open(self._cert_path, "wb") as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))
        with open(self._key_path, "wb") as f:
            f.write(key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.TraditionalOpenSSL,
                serialization.NoEncryption(),
            ))

        return self._cert_path, self._key_path

    def create_ssl_context(self) -> ssl.SSLContext:
        if not self._cert_path or not self._key_path:
            raise RuntimeError("TLS certificates not generated yet")
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(self._cert_path, self._key_path)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        return ctx

    def cleanup(self) -> None:
        if self._temp_dir and os.path.isdir(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)
        self._temp_dir = None
        self._cert_path = None
        self._key_path = None


def ipaddress_from_string(ip: str):
    import ipaddress
    return ipaddress.ip_address(ip)
