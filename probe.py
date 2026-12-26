"""Lesson 4: Full 4-layer synthetic probe (DNS -> TCP -> TLS -> HTTP) driven by targets.yml."""

from pathlib import Path
import socket
import ssl
import time
from urllib.parse import urlparse

import requests
import yaml


def check_dns(hostname: str) -> tuple[bool, str | None, float, str | None]:
    """Resolve hostname to an IPv4 address and measure DNS lookup time in ms."""
    start = time.perf_counter()
    try:
        ip_address = socket.gethostbyname(hostname)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return True, ip_address, latency_ms, None
    except socket.gaierror as err:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return False, None, latency_ms, str(err)


def check_tcp(ip_address: str, port: int = 443, timeout: float = 5.0) -> tuple[bool, float, str | None]:
    """Perform a TCP handshake to ip_address:port and measure connect time in ms."""
    start = time.perf_counter()
    try:
        with socket.create_connection((ip_address, port), timeout=timeout):
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return True, latency_ms, None
    except OSError as err:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return False, latency_ms, str(err)


def check_tls(
    hostname: str, ip_address: str, port: int = 443, timeout: float = 5.0
) -> tuple[bool, float, float | None, str | None]:
    """Perform a TLS handshake using SNI and return (ok, latency_ms, cert_days_left, error)."""
    context = ssl.create_default_context()
    start = time.perf_counter()
    try:
        with socket.create_connection((ip_address, port), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as tls_sock:
                latency_ms = round((time.perf_counter() - start) * 1000, 2)
                cert = tls_sock.getpeercert()
                expiry_epoch = ssl.cert_time_to_seconds(cert["notAfter"])
                days_left = round((expiry_epoch - time.time()) / 86400, 1)
                return True, latency_ms, days_left, None
    except (ssl.SSLError, OSError, KeyError, ValueError) as err:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return False, latency_ms, None, str(err)


def check_http(url: str, timeout: float = 5.0, proxy: str | None = None) -> tuple[bool, int | None, float, str | None]:
    """Send an HTTP GET request (optionally via proxy) and check for a 2xx/3xx status."""
    proxies = {"http": proxy, "https": proxy} if proxy else None
    start = time.perf_counter()
    try:
        response = requests.get(url, timeout=timeout, proxies=proxies)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        ok = 200 <= response.status_code < 400
        err = None if ok else f"Unexpected HTTP status {response.status_code}"
        return ok, response.status_code, latency_ms, err
    except requests.RequestException as err:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return False, None, latency_ms, str(err)


def probe_target(name: str, url: str, proxy: str | None = None) -> dict:
    """Run DNS, TCP, TLS (for HTTPS), and HTTP checks in order and return structured metrics."""
    parsed = urlparse(url)
    hostname = parsed.hostname or ""
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    result = {
        "name": name,
        "url": url,
        "up": False,
        "dns_ms": 0.0,
        "tcp_ms": 0.0,
        "tls_ms": 0.0,
        "cert_days_left": -1.0,
        "http_status": 0,
        "http_ms": 0.0,
        "error": None,
    }

    dns_ok, ip_address, dns_ms, dns_err = check_dns(hostname)
    result["dns_ms"] = dns_ms
    if not dns_ok:
        result["error"] = f"DNS failed: {dns_err}"
        return result

    tcp_ok, tcp_ms, tcp_err = check_tcp(ip_address, port)
    result["tcp_ms"] = tcp_ms
    if not tcp_ok:
        result["error"] = f"TCP failed: {tcp_err}"
        return result

    if parsed.scheme == "https":
        tls_ok, tls_ms, days_left, tls_err = check_tls(hostname, ip_address, port)
        result["tls_ms"] = tls_ms
        if not tls_ok:
            result["error"] = f"TLS failed: {tls_err}"
            return result
        result["cert_days_left"] = days_left

    http_ok, status_code, http_ms, http_err = check_http(url, proxy=proxy)
    result["http_ms"] = http_ms
    result["http_status"] = status_code or 0
    result["up"] = http_ok
    result["error"] = http_err
    return result


def load_targets(config_path: str | Path = "targets.yml") -> list[dict]:
    """Load probe targets from a YAML config file."""
    with open(config_path, "r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return data.get("targets", [])


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    for entry in load_targets(base_dir / "targets.yml"):
        res = probe_target(entry["name"], entry["url"], entry.get("proxy"))
        print(f"\n--- {res['name']} ({res['url']}) ---")
        if res["up"]:
            print(
                f"[PASS] DNS={res['dns_ms']}ms | TCP={res['tcp_ms']}ms | "
                f"TLS={res['tls_ms']}ms (cert={res['cert_days_left']}d) | "
                f"HTTP {res['http_status']} in {res['http_ms']}ms"
            )
        else:
            print(
                f"[FAIL] HTTP={res['http_status']} | DNS={res['dns_ms']}ms | "
                f"TCP={res['tcp_ms']}ms | TLS={res['tls_ms']}ms | Error: {res['error']}"
            )
