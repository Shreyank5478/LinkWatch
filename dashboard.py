"""Build a standalone local report with no remote dependencies."""

from html import escape
from statistics import median
from math import ceil

CSS = """
*{box-sizing:border-box}body{margin:0;background:#eef3f5;color:#112e40;font:15px Arial,sans-serif}
main{max-width:1040px;margin:auto;padding:28px}header,.row{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
header{font-size:23px;font-weight:bold}header b{color:#00816d}small{font-size:12px;letter-spacing:1px;color:#466175}
section,article{background:white;border:1px solid #dae4e9;border-radius:14px;padding:20px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:20px 0 14px}
strong{display:block;font-size:27px;margin-top:7px}section{margin-top:14px}h2{font-size:18px;margin:0}
table{width:100%;border-collapse:collapse;margin-top:12px;text-align:left;font-variant-numeric:tabular-nums}
th,td{padding:10px 4px;border-top:1px solid #e3ebef;font-size:14px}th{color:#557081;font-size:12px}
.ok,.fail{font-size:12px;font-weight:bold;border-radius:5px;display:inline-block;padding:4px 7px}
.ok{background:#ddf8ef;color:#006956}.fail{background:#fff0e7;color:#a53c13}
i{display:block;height:8px;border-radius:5px;background:#088979}p{line-height:1.5;margin:9px 0 0}
footer{font-size:13px;color:#45647a;margin-top:14px;line-height:1.45}
@media(max-width:680px){main{padding:10px}.stats{grid-template-columns:1fr 1fr}article,section{padding:12px}strong{font-size:21px}th,td{font-size:12px}.chart{display:none}small{font-size:10px}}
"""
ADVICE = {
    "DNS error": "Check the network connection and DNS resolver. No HTTPS request was made.",
    "Timeout": "Retry and compare with another connection.",
    "TLS error": "Check the system clock and certificate validity.",
    "Connection error": "Check connectivity to the destination.",
    "HTTP error": "The server sent an invalid HTTP response.",
}


def render(rows, demo, host):
    times = sorted(r["https_ms"] for r in rows if r["status"] == "OK")
    dns = [r["dns_ms"] for r in rows if r["dns_ms"] != ""]
    peak = max([r["https_ms"] or 0 for r in rows] + [1])

    def ms(value):
        return f"{value:.1f} ms" if value != "" else "—"

    stats = [
        ("PASSED", f"{len(times)}/{len(rows)}"),
        ("MEDIAN DNS", ms(median(dns) if dns else "")),
        ("MEDIAN HTTPS", ms(median(times) if times else "")),
        ("P95 HTTPS", ms(times[ceil(0.95 * len(times)) - 1] if times else "")),
    ]
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>LinkWatch report</title>
<style>{CSS}</style><main><header><span><b>⌁</b> LinkWatch</span>
<small>{'SIMULATED DATA' if demo else 'LOCAL CHECK'} &nbsp; / &nbsp; {escape(host)} &nbsp; / &nbsp; {rows[0]['time'][:10]}</small></header>
<div class="stats">"""
    for label, value in stats:
        html += f"<article><small>{label}</small><strong>{value}</strong></article>"
    html += """</div><section><h2>Connection timeline</h2>
<table><thead><tr><th>Local time</th><th>DNS</th><th>HTTPS</th>
<th class="chart" style="width:35%">HTTPS response time</th><th>Status</th></tr></thead><tbody>"""
    for r in rows:
        t = r["https_ms"]
        style = "ok" if r["status"] == "OK" else "fail"
        bar = (
            ""
            if t == ""
            else f'<i style="width:{100*t/peak:.1f}%;background:{"#088979" if style=="ok" else "#e88445"}"></i>'
        )
        html += f"""<tr><td>{r['time'][11:19]}</td><td>{ms(r['dns_ms'])}</td><td>{ms(t)}</td>
<td class="chart">{bar}</td><td><span class="{style}">{escape(r['status'])}</span></td></tr>"""
    html += "</tbody></table></section><section><h2>What to check</h2>"
    issues = {r["status"] for r in rows if r["status"] != "OK"}
    if not issues:
        html += "<p>All sampled requests succeeded.</p>"
    for issue in sorted(issues):
        html += f'<p><b>{escape(issue)}</b> &nbsp; {ADVICE.get(issue,"The server responded. Check service availability.")}</p>'
    return (
        html
        + """</section><footer>DNS lookups can be cached. HTTPS includes connection setup and any repeated lookup.
HTTPS summaries use successful requests only. P95 uses nearest rank. One site cannot measure overall speed or packet loss.</footer></main></html>"""
    )
