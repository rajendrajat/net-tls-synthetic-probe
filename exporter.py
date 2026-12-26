"""Lesson 5: Prometheus /metrics exporter powered by probe.py."""

import os
from pathlib import Path
import time

from prometheus_client import Gauge, start_http_server

from probe import load_targets, probe_target

LABELS = ["target", "url"]

PROBE_UP = Gauge("probe_up", "1 if target passed all probe layers, 0 otherwise", LABELS)
PROBE_DNS_MS = Gauge("probe_dns_latency_ms", "DNS resolution latency in milliseconds", LABELS)
PROBE_TCP_MS = Gauge("probe_tcp_latency_ms", "TCP connect latency in milliseconds", LABELS)
PROBE_TLS_MS = Gauge("probe_tls_latency_ms", "TLS handshake latency in milliseconds", LABELS)
PROBE_CERT_DAYS = Gauge("probe_tls_cert_expiry_days", "Days until TLS certificate expires (-1 if unavailable)", LABELS)
PROBE_HTTP_STATUS = Gauge("probe_http_status_code", "HTTP status code returned (0 if request failed)", LABELS)
PROBE_HTTP_MS = Gauge("probe_http_latency_ms", "HTTP response latency in milliseconds", LABELS)


def update_metrics(targets_file: Path) -> None:
    """Run probes for all configured targets and update Prometheus Gauge values."""
    for entry in load_targets(targets_file):
        name = entry["name"]
        url = entry["url"]
        res = probe_target(name, url, entry.get("proxy"))

        PROBE_UP.labels(target=name, url=url).set(1 if res["up"] else 0)
        PROBE_DNS_MS.labels(target=name, url=url).set(res["dns_ms"])
        PROBE_TCP_MS.labels(target=name, url=url).set(res["tcp_ms"])
        PROBE_TLS_MS.labels(target=name, url=url).set(res["tls_ms"])
        PROBE_CERT_DAYS.labels(target=name, url=url).set(res["cert_days_left"])
        PROBE_HTTP_STATUS.labels(target=name, url=url).set(res["http_status"])
        PROBE_HTTP_MS.labels(target=name, url=url).set(res["http_ms"])

        state = "PASS" if res["up"] else f"FAIL ({res['error']})"
        print(f"[probe] {name}: {state}")


def main() -> None:
    """Start the Prometheus HTTP server and continuously refresh target metrics."""
    base_dir = Path(__file__).resolve().parent
    port = int(os.getenv("METRICS_PORT", "8000"))
    interval = int(os.getenv("PROBE_INTERVAL_SECONDS", "30"))
    targets_file = Path(os.getenv("TARGETS_FILE", str(base_dir / "targets.yml")))

    start_http_server(port)
    print(f"Prometheus metrics available at http://localhost:{port}/metrics (interval={interval}s)")

    while True:
        try:
            update_metrics(targets_file)
        except Exception as exc:  # Keep exporter alive if a config reload fails temporarily
            print(f"[error] Probe cycle failed: {exc}")
        time.sleep(interval)


if __name__ == "__main__":
    main()
