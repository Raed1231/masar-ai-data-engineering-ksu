"""Build the PROJECT_README charts from my own committed run reports.

Run from the repository root:  python student/images/make_charts.py
Writes one light and one dark SVG per chart into student/images/.
Plain Python only (no plotting library); numbers are read from student/results.
"""
from __future__ import annotations
import glob
import json
import os
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"

THEMES = {
    "light": {"surface": "#ffffff", "ink": "#191919", "ink2": "#666666", "grid": "#e7e7e7",
              "axis": "#c2c2c2", "s1": "#257de0", "s2": "#f47230", "ring": "rgba(11,11,11,0.10)"},
    "dark": {"surface": "#191919", "ink": "#efefef", "ink2": "#9c9c9c", "grid": "#303030",
             "axis": "#474747", "s1": "#338ced", "s2": "#e76624", "ring": "rgba(255,255,255,0.10)"},
}
FONT = 'system-ui, -apple-system, &quot;Segoe UI&quot;, sans-serif'


def load(rel: str) -> dict:
    """Read a JSON report; long Windows paths need the extended-length prefix."""
    path = os.path.abspath(RESULTS / rel)
    if os.name == "nt" and not path.startswith("\\\\?\\"):
        path = "\\\\?\\" + path
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def find(pattern: str) -> str:
    base = os.path.abspath(RESULTS)
    if os.name == "nt":
        base = "\\\\?\\" + base
    hits = sorted(glob.glob(os.path.join(base, pattern)))
    if not hits:
        raise FileNotFoundError(pattern)
    return os.path.relpath(hits[-1].replace("\\\\?\\", ""), os.path.abspath(RESULTS))


def text(x, y, s, t, size=12, weight=400, fill="ink", anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{t[fill]}" text-anchor="{anchor}"{extra}>{escape(str(s))}</text>')


def hbar(x0, y, x1, h, fill, r=4):
    """Horizontal bar anchored at x0 with a rounded data end at x1."""
    r = min(r, (x1 - x0) / 2, h / 2)
    return (f'<path d="M{x0:.1f},{y:.1f} H{x1 - r:.1f} Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f} '
            f'V{y + h - r:.1f} Q{x1:.1f},{y + h:.1f} {x1 - r:.1f},{y + h:.1f} H{x0:.1f} Z" fill="{fill}"/>')


def frame(w, h, t, title, subtitle, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}">'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="8" fill="{t["surface"]}" stroke="{t["ring"]}"/>'
            + text(20, 30, title, t, 15, 600) + text(20, 50, subtitle, t, 12, 400, "ink2") + body + "</svg>")


def legend(x, y, items, t):
    out, cx = [], x
    for label, key in items:
        out.append(f'<rect x="{cx}" y="{y - 9}" width="10" height="10" rx="2" fill="{t[key]}"/>')
        out.append(text(cx + 16, y, label, t, 12, 400, "ink2"))
        cx += 26 + 7 * len(label)
    return "".join(out)


def grouped_bars(t, groups, series, title, subtitle, xmax, step):
    """Horizontal grouped bars: groups = [(label, [v1, v2])]; series = [(name, key)]."""
    w, left, right, top = 720, 230, 60, 92
    bh, gap, ggap = 14, 2, 18
    gh = len(series) * bh + (len(series) - 1) * gap
    h = top + len(groups) * (gh + ggap) + 34
    sx = lambda v: left + (w - left - right) * v / xmax
    body = [legend(20, 74, series, t)]
    plot_bottom = top + len(groups) * (gh + ggap) - ggap + 6
    for v in range(0, xmax + 1, step):
        body.append(f'<line x1="{sx(v):.1f}" y1="{top - 6}" x2="{sx(v):.1f}" y2="{plot_bottom}" stroke="{t["grid"]}" stroke-width="1"/>')
        body.append(text(sx(v), plot_bottom + 16, v, t, 11, 400, "ink2", "middle", ' font-variant-numeric="tabular-nums"'))
    body.append(f'<line x1="{left}" y1="{top - 6}" x2="{left}" y2="{plot_bottom}" stroke="{t["axis"]}" stroke-width="1"/>')
    y = top
    for label, values in groups:
        body.append(text(left - 12, y + gh / 2 + 4, label, t, 12, 400, "ink", "end"))
        for i, ((_, key), v) in enumerate(zip(series, values)):
            by = y + i * (bh + gap)
            body.append(hbar(left, by, sx(v), bh, t[key]))
            shown = f"{v:,.2f}" if isinstance(v, float) else v
            body.append(text(sx(v) + 6, by + bh - 3, shown, t, 11, 600, "ink", "start", ' font-variant-numeric="tabular-nums"'))
        y += gh + ggap
    return frame(w, h, t, title, subtitle, "".join(body))


def line_chart(t, xlabels, series, title, subtitle, ymin, ymax, step):
    """Two-series step line with markers; series = [(name, key, values)]."""
    w, h, left, right, top, bottom, pad = 720, 300, 56, 130, 92, 54, 34
    n = len(xlabels)
    sx = lambda i: left + pad + (w - left - right - 2 * pad) * (i / (n - 1))
    sy = lambda v: top + (h - top - bottom) * (1 - (v - ymin) / (ymax - ymin))
    body = [legend(20, 74, [(name, key) for name, key, _ in series], t)]
    for v in range(ymin, ymax + 1, step):
        body.append(f'<line x1="{left}" y1="{sy(v):.1f}" x2="{w - right}" y2="{sy(v):.1f}" stroke="{t["grid"]}" stroke-width="1"/>')
        body.append(text(left - 8, sy(v) + 4, v, t, 11, 400, "ink2", "end", ' font-variant-numeric="tabular-nums"'))
    for i, lab in enumerate(xlabels):
        for k, part in enumerate(lab.split("\n")):
            body.append(text(sx(i), h - bottom + 18 + k * 14, part, t, 11, 400, "ink2", "middle"))
    first, second = series[0][2], series[1][2]
    # Draw the second series underneath so the first stays visible where they coincide.
    for name, key, values in reversed(series):
        pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(values))
        body.append(f'<polyline points="{pts}" fill="none" stroke="{t[key]}" stroke-width="2" stroke-linejoin="round"/>')
        for i, v in enumerate(values):
            body.append(f'<circle cx="{sx(i):.1f}" cy="{sy(v):.1f}" r="4.5" fill="{t[key]}" stroke="{t["surface"]}" stroke-width="2"/>')
    for idx, (name, key, values) in enumerate(series):
        for i, v in enumerate(values):
            if i and v == values[i - 1]:
                continue  # label only where the value changes
            same = first[i] == second[i]
            if same and idx == 1:
                continue  # one combined label is drawn for the first series
            label = f"{v} (both)" if same else v
            below = idx == 1 and sy(v) + 18 < h - bottom - 2
            body.append(text(sx(i), sy(v) + (18 if below else -10), label, t, 11, 600, "ink", "middle",
                             ' font-variant-numeric="tabular-nums"'))
    end_gap = abs(sy(first[-1]) - sy(second[-1]))
    for idx, (name, key, values) in enumerate(series):
        nudge = 0 if end_gap >= 16 else (-7 if idx == 0 else 7)
        body.append(text(sx(n - 1) + 12, sy(values[-1]) + 4 + nudge, name, t, 12, 600, "ink"))
    return frame(w, h, t, title, subtitle, "".join(body))


def dot_plot(t, rows, title, subtitle, xmax, step):
    """One row per variant: individual samples as dots plus a median tick."""
    w, left, right, top, rh = 720, 150, 60, 80, 46
    h = top + len(rows) * rh + 40
    sx = lambda v: left + (w - left - right) * v / xmax
    body, bottom = [], top + len(rows) * rh
    for k in range(0, int(xmax / step) + 1):
        v = round(k * step, 2)
        body.append(f'<line x1="{sx(v):.1f}" y1="{top - 4}" x2="{sx(v):.1f}" y2="{bottom}" stroke="{t["grid"]}" stroke-width="1"/>')
        body.append(text(sx(v), bottom + 16, f"{v:g} s", t, 11, 400, "ink2", "middle"))
    for r, (label, samples, median) in enumerate(rows):
        cy = top + r * rh + rh / 2
        body.append(text(left - 12, cy + 4, label, t, 12, 400, "ink", "end"))
        body.append(f'<line x1="{left}" y1="{cy:.1f}" x2="{w - right}" y2="{cy:.1f}" stroke="{t["axis"]}" stroke-width="1"/>')
        for s in samples:
            body.append(f'<circle cx="{sx(s):.1f}" cy="{cy:.1f}" r="5" fill="{t["s1"]}" stroke="{t["surface"]}" stroke-width="2"/>')
        body.append(f'<line x1="{sx(median):.1f}" y1="{cy - 12:.1f}" x2="{sx(median):.1f}" y2="{cy + 12:.1f}" stroke="{t["ink"]}" stroke-width="2"/>')
        body.append(text(sx(median), cy - 16, f"median {median:.2f} s", t, 11, 600, "ink", "middle"))
    return frame(w, h, t, title, subtitle, "".join(body))


def main():
    d1, d2, d4, d5 = (load(f"day0{n}/day0{n}_metrics.json")["metrics"] for n in (1, 2, 4, 5))
    silver = load(find("day02/*/reports/day02_silver.json"))
    stream = load(find("day04/*/reports/day04/*/streaming.json"))
    serving = load(find("day05/*/reports/day05_serving_latest.json"))
    bench = load(find("day01/*/reports/benchmark.json"))

    charts = {
        "arrivals_vs_records": lambda t: grouped_bars(
            t,
            [("Day 1 · Bronze trip files", [d1["bronze_trip_receipts"], d1["unique_trips"]]),
             ("Day 2 · Bronze after late trips", [d2["bronze_trip_receipts"], d2["silver_trips"]]),
             ("Day 4 · Kafka GPS messages", [d4["transport_receipts"], d4["unique_events"]]),
             ("Day 4 · Quality candidate", [d4["candidate_rows"], d4["approved_rows"]])],
            [("Rows that arrived", "s1"), ("Trusted business records", "s2")],
            "What arrived vs. what is real",
            "Repeated deliveries, replays and bad rows never become extra business records",
            250, 50),
        "silver_scenarios": lambda t: line_chart(
            t,
            ["Base +\nreplay", "Same-input\nrerun", "Late\nbatch", "Same-batch\nretry", "Intentional\nredelivery"],
            [("Bronze receipts", "s1", [s["bronze_receipts"] for s in silver["stages"]]),
             ("Silver trips", "s2", [s["silver_rows"] for s in silver["stages"]])],
            "Day 2 · Five delivery scenarios",
            "Receipts grow with every new delivery; trips grow only when new trip_ids arrive",
            60, 160, 20),
        "kafka_phases": lambda t: line_chart(
            t,
            ["Base", "Restart\n(same checkpoint)", "Replay\n(2 duplicates)", "Late event"],
            [("Kafka records", "s1", [p["transport_rows"] for p in stream["phases"]]),
             ("Distinct events", "s2", [p["unique_event_ids"] for p in stream["phases"]])],
            "Day 4 · Kafka streaming phases",
            "Replayed messages get new offsets but keep their event_id; the late event is kept",
            212, 222, 2),
        "fare_by_zone": lambda t: grouped_bars(
            t,
            [(f'{z["zone_key"]} · {z["trip_count"]} trips', [float(z["total_fare_sar"])]) for z in serving["bi_summary"]],
            [("Total fare (SAR)", "s1")],
            f'Day 5 · BI fare by zone (total SAR {sum(float(z["total_fare_sar"]) for z in serving["bi_summary"]):,.2f})',
            "Spark SQL over the pinned bi.fact_trips release; reconciles to 75 trips",
            800, 100),
        "scan_timings": lambda t: dot_plot(
            t,
            [("CSV file", bench["measurements"]["csv"]["samples_s"], bench["measurements"]["csv"]["median_s"]),
             ("Delta (version 0)", bench["measurements"]["delta_v0"]["samples_s"], bench["measurements"]["delta_v0"]["median_s"])],
            "Day 1 · Scan time on the same 72 trips",
            "4 timed runs each; on a tiny file Delta's log and snapshot work dominate",
            3.5, 0.5),
    }
    for name, build in charts.items():
        for mode, theme in THEMES.items():
            out = HERE / f"{name}_{mode}.svg"
            out.write_text(build(theme), encoding="utf-8")
            print("wrote", out.relative_to(HERE.parent.parent))


if __name__ == "__main__":
    main()
