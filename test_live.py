import json
from threading import Thread
import unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from unittest.mock import patch

from live import Dashboard, Monitor, ThreadingHTTPServer


class LiveTests(unittest.TestCase):
    def setUp(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0), Dashboard)
        self.monitor = server.monitor = Monitor(True)
        self.url = f'http://127.0.0.1:{server.server_port}'
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

    def test_rolling_window(self):
        for _ in range(121):
            self.monitor.rows.append(self.monitor.check())
        with urlopen(self.url + '/samples') as response:
            data = json.load(response)
        self.assertTrue(data['demo'])
        self.assertEqual(len(data['rows']), 120)
        self.assertEqual(data['rows'][0]['dns_ms'], 9)

    def test_csv_labels_simulation(self):
        self.monitor.rows.append(self.monitor.check())
        with urlopen(self.url + '/samples.csv') as response:
            self.assertIn(b',8,112,OK,demo', response.read())

    def test_reject_unknown_host_and_path(self):
        for request, status in [(Request(self.url, headers={'Host':'other.invalid'}),403),
                                (self.url + '/live.py',404)]:
            with self.assertRaises(HTTPError) as error:
                urlopen(request)
            self.assertEqual(error.exception.code, status)

    def test_live_collector(self):
        with patch('live.measure') as measure:
            monitor = Monitor()
            measure.return_value = self.monitor.check()
            measure.side_effect = lambda: (monitor.stop.set(), measure.return_value)[1]
            monitor.collect()
            self.assertEqual(monitor.snapshot(), [measure.return_value])
