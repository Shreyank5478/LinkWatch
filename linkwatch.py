"""Sample DNS and HTTPS response time for a fixed public connectivity check."""

import csv
from datetime import datetime
from http.client import HTTPSConnection, HTTPException
from ssl import SSLError
import argparse
from pathlib import Path
from socket import getaddrinfo
from dashboard import render
from time import perf_counter, sleep
import webbrowser

HOST = "example.com"
ROOT = Path(__file__).resolve().parent


def measure(resolve=getaddrinfo, connect=HTTPSConnection, clock=perf_counter):
    start = clock()
    row = dict(
        time=datetime.now().astimezone().isoformat(timespec="seconds"),
        dns_ms="",
        https_ms="",
        status="DNS error",
    )
    try:
        resolve(HOST, 443)
    except OSError:
        return row
    row["dns_ms"] = round((clock() - start) * 1000, 1)
    start = clock()
    conn = connect(HOST, timeout=5)
    try:
        conn.request("HEAD", "/")
        status = conn.getresponse().status
        row["https_ms"] = round((clock() - start) * 1000, 1)
        row["status"] = "OK" if 200 <= status < 400 else f"HTTP {status}"
    except TimeoutError:
        row["status"] = "Timeout"
    except SSLError:
        row["status"] = "TLS error"
    except OSError:
        row["status"] = "Connection error"
    except HTTPException:
        row["status"] = "HTTP error"
    finally:
        conn.close()
    return row


def report(rows, root=ROOT, demo=False):
    if not rows:
        raise ValueError("At least one sample is required")
    with (root / "samples.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (root / "report.html").write_text(render(rows, demo, HOST), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Simulate a run offline")
    parser.add_argument(
        "--count", type=int, choices=range(1, 61), default=6, metavar="1-60"
    )
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    folder = ROOT / "reports" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True)
    rows = []
    if args.demo:
        for i, (dns, https, status) in enumerate(
            [
                (8, 112, "OK"),
                (9, 105, "OK"),
                ("", "", "DNS error"),
                (12, 301, "HTTP 503"),
                (7, 88, "OK"),
                (9, 120, "OK"),
            ]
        ):
            rows.append(
                dict(
                    time=f"2026-01-01T12:00:{i*5:02d}",
                    dns_ms=dns,
                    https_ms=https,
                    status=status,
                )
            )
        report(rows, folder, True)
    else:
        for i in range(args.count):
            if i:
                sleep(5)
            rows.append(measure())
            print(rows[-1])
            report(rows, folder)
    print(folder / "report.html")
    if not args.no_browser:
        webbrowser.open((folder / "report.html").as_uri())
