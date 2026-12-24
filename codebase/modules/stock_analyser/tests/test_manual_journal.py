"""Close-out engine tests: synthetic bhav bars + journal CSV, hand-computed bps/R."""

import csv
import os
import sqlite3
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data.nse_bhav import SCHEMA  # noqa: E402
from research.manual_journal import (  # noqa: E402
    evaluate_journal, evaluate_s2, main, paired_exits, simulate_hold, simulate_row,
)

FIELDS = ["recorded_at", "symbol", "pattern", "decision", "entry", "invalidation",
          "target", "size_shares", "risk_inr", "thesis"]


def bdays(n):
    out, d = [], date(2026, 1, 2)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def make_db(path):
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    dates = bdays(16)
    bars = []
    # AAA: target via high -> exit 110. entry=100.
    for d, o, h, l, c in [(dates[0], 100, 102, 99, 101), (dates[1], 103, 111, 102, 109)]:
        bars.append(("AAA", d, o, h, l, c))
    # BBB: invalidation close -> exit 188. entry=200.
    for d, o, h, l, c in [(dates[0], 200, 201, 198, 198), (dates[1], 195, 196, 185, 188)]:
        bars.append(("BBB", d, o, h, l, c))
    # CCC: gap through invalidation -> exit open 90. entry=100.
    for d, o, h, l, c in [(dates[0], 100, 101, 99, 99), (dates[1], 90, 91, 89, 90)]:
        bars.append(("CCC", d, o, h, l, c))
    # DDD: flat 16 bars -> time stop on the 15th session, exit close 100.
    for d in dates:
        bars.append(("DDD", d, 100, 101, 99, 100))
    # EEE: still open, MTM at last close 108.
    for d, o, h, l, c in [(dates[0], 100, 106, 99, 105), (dates[1], 101, 109, 100, 108)]:
        bars.append(("EEE", d, o, h, l, c))
    con.executemany(
        "INSERT INTO bhav_eq (symbol, series, date, open, high, low, close) VALUES (?, 'EQ', ?, ?, ?, ?, ?)",
        bars,
    )
    con.commit()
    con.close()
    return dates


def make_journal(path):
    rows = [
        ["2026-01-01", "AAA", "P1_base_breakout", "take", 100, 95, 110],
        ["2026-01-01", "BBB", "P5_gap_continuation", "take", 200, 190, 220],
        ["2026-01-01", "CCC", "P1_base_breakout", "take", 100, 95, 120],
        ["2026-01-01", "DDD", "P1_base_breakout", "take", 100, 90, 130],
        ["2026-01-01", "EEE", "P1_base_breakout", "take", 100, 90, 130],
        ["2026-01-01", "FFF", "P5_gap_continuation", "take", 100, 90, 130],
        ["2026-01-01", "AAA", "P1_base_breakout", "reject", 100, 95, 110],
    ]
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        for r in rows:
            writer.writerow(r + [0, 0, "test"])


def run(tmp_path):
    db = tmp_path / "bhav.db"
    dates = make_db(db)
    journal = tmp_path / "journal.csv"
    make_journal(journal)
    return evaluate_journal(str(journal), str(db)), dates


def by_symbol(payload):
    return {t["symbol"]: t for t in payload["trades"]}


def test_target_hit(tmp_path):
    payload, _ = run(tmp_path)
    t = by_symbol(payload)["AAA"]
    assert t["status"] == "CLOSED" and t["exit_reason"] == "target"
    assert t["sim_entry"] == 100 and t["exit_price"] == 110
    assert t["gross_bps"] == 1000 and t["net_bps"] == 954 and t["stress_net_bps"] == 908
    assert t["R_gross"] == 2.0
    assert t["MAE_pct"] == -0.01 and t["MFE_pct"] == 0.11


def test_invalidation_close(tmp_path):
    t = by_symbol(run(tmp_path)[0])["BBB"]
    assert t["exit_reason"] == "invalidation" and t["exit_price"] == 188
    assert t["gross_bps"] == -600 and t["net_bps"] == -646
    assert t["R_gross"] == -1.2
    assert t["MAE_pct"] == -0.075 and t["MFE_pct"] == 0.005


def test_gap_through_invalidation(tmp_path):
    t = by_symbol(run(tmp_path)[0])["CCC"]
    assert t["exit_reason"] == "gap_invalidation" and t["exit_price"] == 90
    assert t["gross_bps"] == -1000 and t["R_gross"] == -2.0


def test_time_stop_on_15th_session(tmp_path):
    payload, dates = run(tmp_path)
    t = by_symbol(payload)["DDD"]
    assert t["exit_reason"] == "time_stop"
    assert t["exit_date"] == dates[14]  # entry bar = session 1
    assert t["net_bps"] == -46


def test_open_mtm(tmp_path):
    t = by_symbol(run(tmp_path)[0])["EEE"]
    assert t["status"] == "OPEN"
    assert t["last_close"] == 108
    assert t["unrealized_bps"] == 800
    assert t["dist_to_invalidation_pct"] == round((108 - 90) / 108 * 100, 4)


def test_open_pending_without_bars(tmp_path):
    t = by_symbol(run(tmp_path)[0])["FFF"]
    assert t["status"] == "OPEN_PENDING"


def test_summary_counts_and_expectancy(tmp_path):
    summary = run(tmp_path)[0]["summary"]
    assert summary["taken"] == 6 and summary["rejected"] == 1
    assert summary["closed"] == 4 and summary["open"] == 2
    assert summary["expectancy_net_bps"] == -196.0
    assert summary["hit_rate"] == 0.25
    assert summary["avg_R"] == -0.3
    assert summary["by_pattern"]["P1"] == {
        "closed": 3, "expectancy_net_bps": -46.0, "avg_R": 0.0}
    assert summary["by_pattern"]["P5"] == {
        "closed": 1, "expectancy_net_bps": -646, "avg_R": -1.2}


def test_missing_journal_is_empty_ok(tmp_path, capsys):
    db = tmp_path / "bhav.db"
    make_db(db)
    assert main(["--journal", str(tmp_path / "absent.csv"), "--db", str(db)]) == 0
    out = capsys.readouterr().out
    assert '"trades": []' in out and "no journal yet" in out


def test_no_fill_guard_both_modes_and_both_sides(tmp_path):
    """O6: entry bar opening beyond target/stop -> NO_FILL only when guarded."""
    db = tmp_path / "nf.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    dates = bdays(4)
    bars = [
        ("GAPUP", dates[0], 100, 101, 99, 100), ("GAPUP", dates[1], 131, 132, 130, 131),
        ("GAPDN", dates[0], 100, 101, 99, 100), ("GAPDN", dates[1], 90, 91, 89, 90),
    ]
    con.executemany(
        "INSERT INTO bhav_eq (symbol, series, date, open, high, low, close) "
        "VALUES (?, 'EQ', ?, ?, ?, ?, ?)", bars)
    con.commit()
    con.close()
    journal = tmp_path / "nf.csv"
    with open(journal, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        writer.writerow([dates[0], "GAPUP", "P1_base_breakout", "take", 100, 90, 130, 0, 0, "t"])
        writer.writerow([dates[0], "GAPDN", "P1_base_breakout", "take", 100, 95, 120, 0, 0, "t"])

    legacy = by_symbol(evaluate_journal(str(journal), str(db)))
    assert legacy["GAPUP"]["exit_reason"] == "gap_target" and legacy["GAPUP"]["exit_price"] == 131
    assert legacy["GAPDN"]["exit_reason"] == "gap_invalidation" and legacy["GAPDN"]["exit_price"] == 90
    assert legacy["GAPUP"]["sim_version"] == "v1-legacy"

    guarded = by_symbol(evaluate_journal(str(journal), str(db), no_fill_guard=True))
    for symbol, px in (("GAPUP", 131), ("GAPDN", 90)):
        t = guarded[symbol]
        assert t["status"] == "NO_FILL" and t["exit_reason"] == "no_fill"
        assert t["sim_version"] == "v2-guards"
        assert t["exit_price"] == px
        assert (t["gross_bps"], t["net_bps"], t["stress_net_bps"], t["R_gross"]) == (0.0, 0.0, 0.0, 0.0)


def test_corp_action_guard_review_ca(tmp_path):
    """O1: a split-like day inside the hold window -> REVIEW_CA only when guarded."""
    db = tmp_path / "ca.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    dates = bdays(4)
    bars = [
        ("SPLIT", dates[0], 100, 100, 101, 99, 100),
        ("SPLIT", dates[1], 100, 100, 101, 99, 100),
        ("SPLIT", dates[2], 100, 50, 51, 49, 50),    # 1:2 split
        ("SPLIT", dates[3], 50, 51, 52, 50, 51),
    ]
    con.executemany(
        "INSERT INTO bhav_eq (symbol, series, date, prev_close, open, high, low, close) "
        "VALUES (?, 'EQ', ?, ?, ?, ?, ?, ?)", bars)
    con.commit()
    con.close()
    journal = tmp_path / "ca.csv"
    with open(journal, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        writer.writerow([dates[0], "SPLIT", "P1_base_breakout", "take", 100, 90, 130, 0, 0, "t"])

    legacy = evaluate_journal(str(journal), str(db))
    assert legacy["trades"][0]["status"] == "CLOSED"
    assert legacy["trades"][0]["exit_reason"] == "gap_invalidation"
    assert legacy["summary"]["review_ca"] == 0

    guarded = evaluate_journal(str(journal), str(db), corp_action_guard=True)
    t = guarded["trades"][0]
    assert t["status"] == "REVIEW_CA" and t["exit_reason"] == "review_ca"
    assert t["sim_entry"] == 100 and t["entry_date"] == dates[1]  # first bar after recorded_at
    assert "gross_bps" not in t and "net_bps" not in t and "R_gross" not in t
    assert guarded["summary"]["review_ca"] == 1
    assert guarded["summary"]["closed"] == 0

    table = tmp_path / "actions.csv"
    table.write_text(f"symbol,ex_date,ratio\nSPLIT,{dates[2]},0.5\n")
    from research.event_prep import load_corp_actions
    adjusted = evaluate_journal(str(journal), str(db), corp_action_guard=True,
                                corp_actions=load_corp_actions(table))
    t2 = adjusted["trades"][0]
    assert t2["status"] != "REVIEW_CA"
    assert t2["exit_reason"] != "gap_invalidation"   # split no longer fakes a gap exit


def test_simulate_rejects_opt_in(tmp_path):
    """O7: default = takes only; opt-in adds reject rows + by_decision."""
    db = tmp_path / "bhav.db"
    make_db(db)
    journal = tmp_path / "journal.csv"
    make_journal(journal)
    legacy = evaluate_journal(str(journal), str(db))
    assert len(legacy["trades"]) == 6 and "by_decision" not in legacy["summary"]
    both = evaluate_journal(str(journal), str(db), simulate_rejects=True)
    assert len(both["trades"]) == 7
    assert both["trades"][-1]["decision"] == "reject"
    assert set(both["summary"]["by_decision"]) == {"take", "reject"}
    assert both["summary"]["by_decision"]["reject"]["closed"] == 1
    assert both["summary"]["expectancy_net_bps"] == legacy["summary"]["expectancy_net_bps"]


def test_label_coverage_gate(tmp_path):
    import json
    from research.manual_journal import label_coverage
    man = tmp_path / "manifests"
    man.mkdir()
    (man / "2026-01-05-aaa.json").write_text(json.dumps(
        {"screen_date": "2026-01-05", "items": {"AAA|P1|2026-01-05": {}}}))
    (man / "2026-01-06-bbb.json").write_text(json.dumps(
        {"screen_date": "2026-01-06", "items": {"BBB|P2|2026-01-06": {}}}))
    labels = tmp_path / "labels.jsonl"
    labels.write_text(json.dumps({"key": "AAA|P1|2026-01-05"}) + "\n")
    out = label_coverage(str(man), str(labels))
    assert out["dates"] == 2 and out["dates_dropped"] == 1
    assert out["verdict"] == "NOT MET"      # 50% > 10%
    labels.write_text(json.dumps({"key": "AAA|P1|2026-01-05"}) + "\n"
                      + json.dumps({"key": "BBB|P2|2026-01-06"}) + "\n")
    assert label_coverage(str(man), str(labels))["verdict"] == "OK"


def test_evaluate_s2_from_labels_and_manifest(tmp_path):
    import json
    db = tmp_path / "bhav.db"
    make_db(db)
    manifests = tmp_path / "manifests"
    manifests.mkdir()
    (manifests / "a.json").write_text(json.dumps({"screen_date": "2026-01-05", "items": {
        "AAA|P1|2026-01-02": {"symbol": "AAA", "pattern": "P1_base_breakout",
                             "trigger_date": "2026-01-02", "entry": 100,
                             "invalidation": 95, "target": 110}}}))
    (manifests / "b.json").write_text(json.dumps({"screen_date": "2026-01-06", "items": {
        "BBB|P5|2026-01-02": {"symbol": "BBB", "pattern": "P5_gap_continuation",
                             "trigger_date": "2026-01-02", "entry": 200,
                             "invalidation": 190, "target": 220},
        "CCC|P1|2026-01-02": {"symbol": "CCC", "pattern": "P1_base_breakout",
                             "trigger_date": "2026-01-02", "entry": 100,
                             "invalidation": 95, "target": 120}}}))
    labels = tmp_path / "labels.jsonl"
    labels.write_text(json.dumps({"key": "AAA|P1|2026-01-02", "label": "APPROVE"}) + "\n"
                      + json.dumps({"key": "BBB|P5|2026-01-02", "label": "REJECT"}) + "\n")
    out = evaluate_s2("", str(db), labels_path=str(labels),
                      manifest_dir=str(manifests), n_perm=50)
    assert out["coverage"]["dates"] == 2 and out["coverage"]["dates_dropped"] == 1
    assert out["coverage"]["verdict"] == "NOT MET"      # 50% > 10%
    assert out["arms"]["APPROVE"]["n"] == 0             # next open is only 6.8% below target
    assert out["arms"]["REJECT"]["n"] == 0              # BBB's whole date is dropped
    labels.write_text(labels.read_text() + json.dumps(
        {"key": "CCC|P1|2026-01-02", "label": "REJECT"}) + "\n")
    out2 = evaluate_s2("", str(db), labels_path=str(labels),
                       manifest_dir=str(manifests), n_perm=50)
    assert out2["coverage"]["verdict"] == "OK"
    assert out2["arms"]["REJECT"]["n"] == 1


def test_simulate_hold_vs_rule_target(tmp_path):
    """S4: rule exits early at target; the hold twin runs to the 15th session."""
    db = tmp_path / "pair.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    dates = bdays(20)
    bars = []
    for i, d in enumerate(dates):
        o, h, l, c = 100.0, 100.0, 100.0, 100.0
        if i == 1:
            h, c = 111.0, 105.0
        elif i >= 2:
            h, c = 121.0, 120.0
        bars.append(("PAIR", d, o, h, l, c))
    con.executemany(
        "INSERT INTO bhav_eq (symbol, series, date, open, high, low, close) "
        "VALUES (?, 'EQ', ?, ?, ?, ?, ?)", bars)
    con.commit()
    row = {"recorded_at": "2026-01-01", "symbol": "PAIR", "pattern": "P1_base_breakout",
           "decision": "take", "entry": 100, "invalidation": 90, "target": 110}
    rule = simulate_row(con, row)
    hold = simulate_hold(con, row)
    con.close()
    assert rule["status"] == "CLOSED" and rule["exit_reason"] == "target"
    assert rule["exit_price"] == 110 and rule["net_bps"] == 954
    assert hold["status"] == "CLOSED" and hold["exit_reason"] == "time_stop"
    assert hold["exit_date"] == dates[14] and hold["exit_price"] == 120
    assert hold["net_bps"] == 1954
    assert rule["net_bps"] - hold["net_bps"] == -1000


def test_paired_exits_deterministic(tmp_path):
    db = tmp_path / "pair.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    dates = bdays(45)
    bars = [(s, d, 100.0, 101.0, 99.0, 100.0) for s in ("AAA", "BBB") for d in dates]
    con.executemany(
        "INSERT INTO bhav_eq (symbol, series, date, open, high, low, close) "
        "VALUES (?, 'EQ', ?, ?, ?, ?, ?)", bars)
    con.commit()
    con.close()
    journal = tmp_path / "pair.csv"
    with open(journal, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        writer.writerow([dates[0], "AAA", "P1_base_breakout", "take", 100, 90, 101, 0, 0, "t"])
        writer.writerow([dates[22], "BBB", "P1_base_breakout", "take", 100, 90, 101, 0, 0, "t"])
    out = paired_exits(str(journal), str(db))
    assert out["n_pairs"] == 2
    assert out["mean_diff_bps"] == 100.0       # rule target (+54) vs hold (-46)
    assert out["hold_expectancy_net46"] == -46.0
    assert out["lb95_bps"] == 100.0
    assert paired_exits(str(journal), str(db)) == out   # deterministic per seed


def test_evaluate_s2_label_arms_stratified(tmp_path):
    """S2: arms split by label, guards forced, NO_FILL dropped, strata paired."""
    db = tmp_path / "bhav.db"
    make_db(db)
    journal = tmp_path / "s2.csv"
    fields = ["recorded_at", "symbol", "pattern", "decision", "entry", "invalidation",
              "target", "label", "screen_date"]
    rows = [
        ["2026-01-01", "AAA", "P1_base_breakout", "take", 100, 95, 110, "APPROVE", "2026-01-05"],
        ["2026-01-01", "DDD", "P1_base_breakout", "take", 100, 90, 130, "APPROVE", "2026-01-05"],
        ["2026-01-01", "BBB", "P1_base_breakout", "take", 200, 190, 220, "REJECT", "2026-01-05"],
        ["2026-01-01", "CCC", "P1_base_breakout", "take", 100, 101, 120, "REJECT", "2026-01-05"],
        ["2026-01-01", "EEE", "P1_base_breakout", "take", 100, 90, 130, "", "2026-01-05"],
    ]
    with open(journal, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        writer.writerows(rows)
    out = evaluate_s2(str(journal), str(db), n_perm=200)
    assert out["unlabelled"] == 1
    assert out["arms"]["APPROVE"]["n"] == 2      # AAA target + DDD time stop
    assert out["arms"]["REJECT"]["n"] == 1       # CCC is NO_FILL (open 90 <= inv 95)
    assert out["strata_pairs"] == 1
    assert out["stratified_diff_bps"] is not None
    assert 0.0 <= out["p_one_sided"] <= 1.0
    assert out == evaluate_s2(str(journal), str(db), n_perm=200)   # deterministic
