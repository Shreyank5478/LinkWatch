# LinkWatch

How long did DNS take, and did the web server actually respond? LinkWatch records both parts of a connectivity check and writes a local HTML dashboard and CSV. It runs on Python 3.10+ using only the standard library.

![Six simulated checks, including DNS failure and HTTP 503](docs/demo.gif)

[Read the network monitoring walkthrough](https://shreyank-parmar.vercel.app/projects/linkwatch)

## Live dashboard

Run `python live.py` for real checks or `python live.py --demo` for an offline simulation with a DNS failure and an HTTP 503. Add `--no-browser` to open the printed local URL manually.

The dashboard shows the last 120 checks, the median successful HTTPS time, a response-time chart and a CSV download. One background worker waits five seconds after each check. Opening more tabs does not generate extra checks. Orange bars indicate failures, with a short marker for missing timings.

The server listens only on 127.0.0.1. Stop it with Ctrl+C in the terminal. Closing the browser leaves the monitor running. Export before stopping to keep a copy.

## Try it offline

```bash
git clone https://github.com/Shreyank5478/LinkWatch.git
cd LinkWatch
python linkwatch.py --demo
```

On Windows you can use `py` in place of `python`. The demo uses six simulated samples and makes no network requests.

## Measure a connection

```bash
python linkwatch.py --count 12
```

Each sample looks up `example.com` and sends an HTTPS HEAD request if DNS succeeds. Checks pause five seconds between attempts. Each run gets a new folder in `reports/`. Open `report.html` or compare `samples.csv` from two networks. Add `--no-browser` for terminal-only use.

| Observation | Interpretation |
| --- | --- |
| DNS error | The system resolver failed. No HTTPS request was sent. |
| TLS error | A secure connection could not be established. Check the clock and certificate. |
| HTTP 503 | The server responded but reported that the service was unavailable. |
| High HTTPS time | Review the timeline. The request includes connection setup, any repeated lookup and time to response headers. |

The median and nearest-rank 95th percentile for HTTPS use successful responses only. Cached DNS results can be very fast. These measurements cover one destination and do not measure download speed or packet loss.

## Tests

```bash
python -m unittest -v
```

The 11 tests cover both the measurements and the dashboard.

- [Seven measurement and report tests](test_linkwatch.py) check timing, DNS failures, timeouts, HTTP and TLS errors, percentile calculations and empty input.
- [Four dashboard tests](test_live.py) check the collector, the 120-sample limit, CSV labelling and how the local server handles unknown hosts and paths.

[Try the interactive demo](https://shreyank-parmar.vercel.app/projects/linkwatch#explore) · [View the test results](https://shreyank-parmar.vercel.app/checks/linkwatch.txt) · [Measurement code](linkwatch.py) · [Report renderer](dashboard.py)
