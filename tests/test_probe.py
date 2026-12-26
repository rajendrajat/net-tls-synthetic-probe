"""Lesson 10: Unit tests for probe.py (runs fast without internet using mocks)."""

from unittest.mock import patch

import probe


def test_probe_target_stops_when_dns_fails():
    """If DNS fails, TCP/TLS/HTTP should not run and probe_target should report down."""
    with patch("probe.check_dns", return_value=(False, None, 12.5, "DNS timeout")) as mock_dns, \
         patch("probe.check_tcp") as mock_tcp:
        res = probe.probe_target("broken-dns", "https://nonexistent.example.com")

    mock_dns.assert_called_once_with("nonexistent.example.com")
    mock_tcp.assert_not_called()
    assert res["up"] is False
    assert res["dns_ms"] == 12.5
    assert "DNS failed" in res["error"]


def test_probe_target_full_https_pass():
    """When DNS, TCP, TLS, and HTTP all pass, probe_target returns up=True with metrics."""
    with patch("probe.check_dns", return_value=(True, "1.2.3.4", 5.0, None)), \
         patch("probe.check_tcp", return_value=(True, 10.0, None)), \
         patch("probe.check_tls", return_value=(True, 25.0, 60.5, None)), \
         patch("probe.check_http", return_value=(True, 200, 120.0, None)):
        res = probe.probe_target("healthy-site", "https://example.com")

    assert res["up"] is True
    assert res["cert_days_left"] == 60.5
    assert res["http_status"] == 200
    assert res["error"] is None


def test_probe_target_skips_tls_for_plain_http():
    """Plain HTTP targets should skip check_tls and check port 80 by default."""
    with patch("probe.check_dns", return_value=(True, "1.2.3.4", 4.0, None)), \
         patch("probe.check_tcp", return_value=(True, 8.0, None)) as mock_tcp, \
         patch("probe.check_tls") as mock_tls, \
         patch("probe.check_http", return_value=(True, 200, 50.0, None)):
        res = probe.probe_target("plain-http", "http://example.com")

    mock_tcp.assert_called_once_with("1.2.3.4", 80)
    mock_tls.assert_not_called()
    assert res["up"] is True
