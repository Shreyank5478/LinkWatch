"""Loopback-only LinkWatch dashboard. Run python live.py [--demo]."""
import argparse
import csv
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import json
from threading import Event, Lock, Thread
import webbrowser

from linkwatch import HOST, ROOT, measure


def simulated():
    samples = [(8, 112, 'OK'), (9, 105, 'OK'), ('', '', 'DNS error'),
               (12, 301, 'HTTP 503'), (7, 88, 'OK'), (9, 120, 'OK')]
    while True:
        for dns, https, status in samples:
            yield dict(time=datetime.now().astimezone().isoformat(timespec='seconds'),
                       dns_ms=dns, https_ms=https, status=status)


class Monitor:
    def __init__(self, demo=False):
        self.demo = demo
        self.rows = deque(maxlen=120)
        self.lock = Lock()
        self.stop = Event()
        self.check = simulated().__next__ if demo else measure

    def collect(self):
        while not self.stop.is_set():
            row = self.check()
            with self.lock:
                self.rows.append(row)
            self.stop.wait(5)

    def snapshot(self):
        with self.lock:
            return list(self.rows)


class Dashboard(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}':
            return self.send_error(403)
        monitor = self.server.monitor
        rows = monitor.snapshot()
        if self.path == '/':
            mime = 'text/html'
            body = (ROOT / 'live.html').read_text(encoding='utf8')
        elif self.path == '/samples':
            mime = 'application/json'
            body = json.dumps(dict(host=HOST, demo=monitor.demo, rows=rows))
        elif self.path == '/samples.csv':
            mime = 'text/csv'
            stream = StringIO()
            writer = csv.DictWriter(stream, fieldnames=['time','dns_ms','https_ms','status','mode'])
            writer.writeheader()
            for row in rows:
                writer.writerow(dict(row, mode='demo' if monitor.demo else 'live'))
            body = stream.getvalue()
        else:
            return self.send_error(404)
        data = body.encode()
        self.send_response(200)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)


def serve(demo=False, open_browser=True):
    with ThreadingHTTPServer(('127.0.0.1', 0), Dashboard) as server:
        server.monitor = Monitor(demo)
        Thread(target=server.monitor.collect, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/'
        print(url, flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.monitor.stop.set()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo', action='store_true')
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    serve(args.demo, not args.no_browser)
