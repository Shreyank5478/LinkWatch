import unittest
from unittest.mock import Mock
from tempfile import TemporaryDirectory
from pathlib import Path
from linkwatch import measure, report


class Checks(unittest.TestCase):
    def test_success(self):
        conn = Mock()
        conn.return_value.getresponse.return_value.status = 200
        r = measure(Mock(), conn, iter([0, 0.01, 0.02, 0.12]).__next__)
        self.assertEqual((r["dns_ms"], r["https_ms"], r["status"]), (10, 100, "OK"))
        conn.return_value.close.assert_called_once()

    def test_dns_failure(self):
        conn = Mock()
        r = measure(Mock(side_effect=OSError), conn)
        conn.assert_not_called()
        with TemporaryDirectory() as d:
            report([r], Path(d))
            self.assertIn("0/1", (Path(d) / "report.html").read_text(encoding="utf8"))

    def test_timeout(self):
        conn = Mock()
        conn.return_value.request.side_effect = TimeoutError
        self.assertEqual(measure(Mock(), conn)["status"], "Timeout")

    def test_service_unavailable(self):
        conn = Mock()
        conn.return_value.getresponse.return_value.status = 503
        self.assertEqual(measure(Mock(), conn)["status"], "HTTP 503")

    def test_bad_certificate(self):
        from ssl import SSLError

        conn = Mock()
        conn.return_value.request.side_effect = SSLError()
        self.assertEqual(measure(Mock(), conn)["status"], "TLS error")
        conn.return_value.close.assert_called_once()

    def test_percentile_excludes_http_errors(self):
        from dashboard import render

        rows = [
            dict(time="2026-01-01T12:00:00", dns_ms=7, https_ms=i, status="OK")
            for i in range(1, 21)
        ]
        rows.append(dict(rows[0], https_ms=900, status="HTTP 503"))
        html = render(rows, True, "example.com")
        self.assertIn("19.0 ms</strong>", html)
        self.assertIn("10.5 ms</strong>", html)
        self.assertIn("SIMULATED DATA", html)

    def test_empty_report_is_rejected(self):
        with self.assertRaises(ValueError):
            report([])
