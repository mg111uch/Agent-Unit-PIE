"""JS<->Python parity golden tests for Filter v1/v2.

Extracts `evaluateFilterV1` from paper_replace.js (whole-file concat needs DOM
stubs) and runs it under node with a stdin/stdout JSON shim, comparing it with
`research.filter_v1.evaluate_filter` on identical synthetic frames.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
STOCK = ROOT / "codebase" / "modules" / "stock_analyser"
REPLACE_JS = ROOT / "codebase" / "frontend" / "stock_paper" / "paper_replace.js"
sys.path.insert(0, str(STOCK))

from research.filter_v1 import evaluate_filter  # noqa: E402


def frame(rows, deliv=None):
    n = len(rows)
    return pd.DataFrame({
        "symbol": ["AAA"] * n,
        "date": pd.bdate_range("2026-01-01", periods=n),
        "open": [r[0] for r in rows], "high": [r[1] for r in rows],
        "low": [r[2] for r in rows], "close": [r[3] for r in rows],
        "qty": [r[4] for r in rows],
        "turnover_lacs": [r[5] for r in rows],
        "deliv_per": deliv if deliv is not None else [60.0] * n,
    })


def bars_json(df):
    return [{
        "date": r["date"].strftime("%Y-%m-%d"), "open": float(r["open"]),
        "high": float(r["high"]), "low": float(r["low"]), "close": float(r["close"]),
        "qty": float(r["qty"]), "turnover_lacs": float(r["turnover_lacs"]),
        "deliv_per": None if pd.isna(r["deliv_per"]) else float(r["deliv_per"]),
    } for _, r in df.iterrows()]


def _extract_js_function(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    depth = 0
    for i in range(start, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                return source[start:i + 1]
    raise AssertionError(f"unbalanced {name}")


def js_filter(bars, ev, cursor, entry):
    node = shutil.which("node")
    if not node:
        pytest.skip("node unavailable")
    source = _extract_js_function(REPLACE_JS.read_text(), "evaluateFilterV1")
    shim = (source + "\nconst input = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
            "console.log(JSON.stringify(evaluateFilterV1(input.bars, input.ev, input.cursor, input.entry)));\n")
    proc = subprocess.run([node, "-e", shim], capture_output=True, text=True,
                          input=json.dumps({"bars": bars, "ev": ev, "cursor": cursor, "entry": entry}))
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def trap_rows():
    rows = [(99, 101, 98, 100, 1000, 1000)] * 13
    price = 100.0
    for _ in range(7):
        price *= 1.045
        rows.append((price, price, price, price, 1000, 1000))
    rows.append((135, 138, 134, 137, 2000, 1000))
    return rows


def clean_rows():
    rows = [(99.5, 101, 99, 100, 1000, 1000)] * 20
    for c in [102, 104, 103.5, 106, 108, 107.5, 112, 114, 116]:
        rows.append((c - 0.5, c + 1, c - 1, c, 1000, 1000))
    for c, q in zip([115, 114.5, 114, 113.5, 113, 112.5, 112, 111.5],
                    [1200, 1100, 1000, 900, 800, 700, 650, 600]):
        rows.append((c - 0.5, c + 1, c - 1, c, q, 1000))
    rows.append((112.5, 113.5, 111, 113, 1800, 1000))
    return rows


def cases():
    out = []
    rows = trap_rows()
    df = frame(rows)
    trig = df["date"].iloc[-1].strftime("%Y-%m-%d")
    out.append(("trap_lock", df, None, {"trigger_date": trig, "invalidation": 130.0, "target": 160.0}, None, trig))

    rows = clean_rows()
    df = frame(rows)
    trig = df["date"].iloc[37].strftime("%Y-%m-%d")
    clean = {"trigger_date": trig, "invalidation": 110.5, "target": 129.0}
    out.append(("clean_pass", df, None, clean, None, trig))
    out.append(("marginal", df, None, {**clean, "level": 111.33}, None, trig))

    deliv = [60.0] * len(rows)
    deliv[37] = 21.6
    out.append(("low_delivery", df, deliv, {**clean, "level": 108.0}, None, trig))
    out.append(("chase_actual", df, None, clean, 113 * 1.10, trig))
    out.append(("economics_actual", df, None,
                {"trigger_date": trig, "invalidation": 90.0, "target": 115.0}, 100.0, trig))

    rows2 = clean_rows() + [(112.5, 114, 112, 113, 1000, 1000)] * 3
    df2 = frame(rows2)
    cursor2 = df2["date"].iloc[-1].strftime("%Y-%m-%d")
    out.append(("freshness", df2, None, clean, None, cursor2))

    # N7_GAP_RISK: wide bars near the trigger push ATR14 above 4% of price.
    rows3 = []
    for i, (o, h, l, c, q, to) in enumerate(clean_rows()):
        rows3.append((o, c + 5, c - 5, c, q, to) if i >= 24 else (o, h, l, c, q, to))
    df3 = frame(rows3)
    out.append(("n7_gap_risk", df3, None, clean, None, trig))

    # P5 clearance skip: level just above the trigger close (negative clearance)
    # is ignored by the P5 profile (CLEARANCE_MIN: null).
    df5 = frame(clean_rows())
    cand5 = {"pattern": "P5_gap_continuation", "trigger_date": trig,
             "invalidation": 110.5, "target": 129.0,
             "level": float(df5["close"].iloc[37]) * 1.01}
    out.append(("p5_clearance_skip", df5, None, cand5, None, trig))

    # missing delivery: N6_CHURN must be skipped on both sides.
    df6 = frame(clean_rows())
    out.append(("missing_delivery", df6, [float("nan")] * len(df6),
                {**clean, "level": 108.0}, None, trig))
    return out


def _assert_parity(name, df, cand, entry, cursor, deliv=None):
    if deliv is not None:
        df = df.copy()
        df["deliv_per"] = deliv
    py = evaluate_filter(df, cand, asof=cursor, entry_price=entry, gates="v3")
    js = js_filter(bars_json(df), cand, cursor, entry)
    assert js["filter_version"] == py["filter_version"], name
    assert js["verdict"] == py["verdict"], name
    assert js["reasons"] == py["reasons"], name
    assert js["entry_basis"] == py["entry_basis"], name
    assert js.get("profile") == py.get("profile"), name
    for key, pv in py["metrics"].items():
        assert js["metrics"].get(key) == pv, f"{name}: metric {key} js={js['metrics'].get(key)} py={pv}"


def test_js_python_parity():
    tested = 0
    for name, df, deliv, cand, entry, cursor in cases():
        _assert_parity(name, df, cand, entry, cursor, deliv=deliv)
        tested += 1
    assert tested >= 6


def test_js_python_profile_parity():
    # P4: trigger volume ~1.06x is inside the relaxed P4 band [1.0, 4.0] but
    # below the default 1.3 floor; Python profiles now apply on both sides.
    df = frame(clean_rows())
    df.loc[37, "qty"] = 1000
    trig = df["date"].iloc[37].strftime("%Y-%m-%d")
    cand = {"pattern": "P4_support_bounce", "trigger_date": trig,
            "invalidation": 110.5, "target": 129.0}
    py = evaluate_filter(df, cand, asof=trig, gates="v3")
    js = js_filter(bars_json(df), cand, trig, None)
    assert py["profile"] == js["profile"] == "P4"
    assert "A4_VOLUME_LIQUIDITY" not in py["reasons"]
    assert "A4_VOLUME_LIQUIDITY" not in js["reasons"]
    assert js["verdict"] == py["verdict"] and js["reasons"] == py["reasons"]

    # P5: non-contracting volume fails A1 by default, but the P5 profile skips A1.
    df5 = frame(clean_rows())
    df5.loc[34:36, "qty"] = 2000
    cand5 = {"pattern": "P5_gap_continuation", "trigger_date": trig,
             "invalidation": 110.5, "target": 129.0}
    py5 = evaluate_filter(df5, cand5, asof=trig, gates="v3")
    js5 = js_filter(bars_json(df5), cand5, trig, None)
    assert py5["profile"] == js5["profile"] == "P5"
    assert "A1_BASE" not in py5["reasons"] and "A1_BASE" not in js5["reasons"]
    assert js5["verdict"] == py5["verdict"] and js5["reasons"] == py5["reasons"]


def test_js_python_gate_edges():
    trig = frame(clean_rows())["date"].iloc[37].strftime("%Y-%m-%d")
    clean = {"trigger_date": trig, "invalidation": 110.5, "target": 129.0}

    rows3 = []
    for i, (o, h, l, c, q, to) in enumerate(clean_rows()):
        rows3.append((o, c + 5, c - 5, c, q, to) if i >= 24 else (o, h, l, c, q, to))
    df3 = frame(rows3)
    py3 = evaluate_filter(df3, clean, asof=trig, gates="v3")
    js3 = js_filter(bars_json(df3), clean, trig, None)
    assert "N7_GAP_RISK" in py3["reasons"] and "N7_GAP_RISK" in js3["reasons"]

    df6 = frame(clean_rows()).assign(deliv_per=float("nan"))
    cand6 = {**clean, "level": 108.0}
    py6 = evaluate_filter(df6, cand6, asof=trig, gates="v3")
    js6 = js_filter(bars_json(df6), cand6, trig, None)
    assert "N6_CHURN" not in py6["reasons"] and "N6_CHURN" not in js6["reasons"]

    df5 = frame(clean_rows())
    cand5 = {"pattern": "P5_gap_continuation", "trigger_date": trig,
             "invalidation": 110.5, "target": 129.0,
             "level": float(df5["close"].iloc[37]) * 1.01}
    py5 = evaluate_filter(df5, cand5, asof=trig, gates="v3")
    js5 = js_filter(bars_json(df5), cand5, trig, None)
    assert "A5_CLEARANCE" not in py5["reasons"] and "A5_CLEARANCE" not in js5["reasons"]

    df4 = frame(clean_rows())
    df4.loc[31:33, "qty"] = 500
    df4.loc[34:36, "qty"] = 2000
    cand4 = {"pattern": "P4_support_bounce", "trigger_date": trig,
             "invalidation": 110.5, "target": 129.0}
    py4 = evaluate_filter(df4, cand4, asof=trig, gates="v3")
    js4 = js_filter(bars_json(df4), cand4, trig, None)
    assert "A1_BASE" not in py4["reasons"] and "A1_BASE" not in js4["reasons"]
