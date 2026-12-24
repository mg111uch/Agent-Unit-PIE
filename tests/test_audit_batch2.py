"""Batch-2 audit tooling: JS skeleton, shell census, truncation guard,
round_close_doc, ui_round and variant-line rendering."""

import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules" / "stock_analyser"))

import backtest_stats  # noqa: E402
import round_close_doc  # noqa: E402
import shell_census  # noqa: E402
import ui_round  # noqa: E402
from agent_core.tools.ast_ops import _skeleton_for, _skeleton_js  # noqa: E402

FIXTURE_JS = """\
const $ = (id) => document.getElementById(id);
function computePosition(pos, bars, cursor) { return {}; }
async function renderReplay() {}
class ChartPanel {}
const update = (x) => x;
module.exports = { computePosition };
$("btn").onclick = () => {};
svg.addEventListener("pointermove", onMove);
"""


# --- 1) JS skeleton ---------------------------------------------------
def test_js_skeleton_fixture():
    text = "\n".join(_skeleton_js(FIXTURE_JS, "fixture.js"))
    assert "--- fixture.js (8 lines, JS skeleton) ---" in text
    assert "computePosition  L2" in text
    assert "renderReplay  L3" in text
    assert "ChartPanel  L4" in text
    assert "update  L5" in text
    assert "handlers" in text and "pointermove" in text and "onclick" in text
    assert "exports" in text and "module.exports" in text


def test_js_skeleton_live_replay_file(tmp_path):
    source = ROOT / "codebase/frontend/stock_paper/paper_replay.js"
    copy = tmp_path / "paper_replay.js"
    copy.write_text(source.read_text())
    text = "\n".join(_skeleton_for(str(copy), copy.name))
    assert "startReplay" in text and "renderReplay" in text
    assert len(text) < 0.15 * len(source.read_text())


# --- 2) shell census --------------------------------------------------
def make_kernel_db(path: Path) -> None:
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE tool_stats(tool_name TEXT, call_count INTEGER)")
    con.executemany("INSERT INTO tool_stats VALUES(?,?)", [("topic_ops", 9), ("shell", 4)])
    con.execute("CREATE TABLE generic_memory(memory_id TEXT, memory_type TEXT, data_json TEXT, created_at REAL)")
    con.execute("INSERT INTO generic_memory VALUES('m1','tool_result',?,0)",
                (json.dumps({"cmd": "conda run -n myenv python x.py"}),))
    con.commit()
    con.close()


def test_shell_census_schema(tmp_path):
    db = tmp_path / "kernel.db"
    make_kernel_db(db)
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "probe.py").write_text("print(1)")
    doc = shell_census.build_census(db, scripts_dir=str(scripts))
    assert set(doc) == {"at", "session_id", "counts", "scripts_24h", "top_tools"}
    assert doc["session_id"] == "standalone"
    assert doc["counts"]["conda_run_prefixes"] == 1
    assert doc["scripts_24h"] == 1
    assert doc["top_tools"][0] == {"tool": "topic_ops", "calls": 9}


def test_shell_census_cli_writes_file(tmp_path):
    db = tmp_path / "kernel.db"
    make_kernel_db(db)
    out = tmp_path / "reports" / "census.json"
    assert shell_census.main(["--db", str(db), "--out", str(out), "--scripts-dir", str(tmp_path)]) == 0
    doc = json.loads(out.read_text())
    assert "counts" in doc and doc["top_tools"][0]["tool"] == "topic_ops"


# --- 3) truncation guard ----------------------------------------------
def test_truncation_warn_smoke(tmp_path):
    ts = (ROOT / ".opencode/plugins/tool-guard/index.ts").read_text()
    match = re.search(r"export function truncationWarn\(.*?\n\}", ts, re.S)
    assert match, "truncationWarn not found in tool-guard"
    helper = tmp_path / "helper.mts"
    old = "line\n" * 10
    helper.write_text(
        match.group(0).replace("export ", "", 1)
        + "\nconsole.log(JSON.stringify({trigger: truncationWarn(" + json.dumps(old)
        + ", 'function f():'), silent: truncationWarn('a\\nb', 'function f():')}));\n")
    proc = subprocess.run(["node", str(helper)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout.strip().splitlines()[-1])
    assert isinstance(out["trigger"], str) and "TRUNCATION-WARN" in out["trigger"]
    assert out["silent"] is None


# --- 4) round_close_doc ----------------------------------------------
def test_round_close_doc_ok(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("alpha\nbeta\n")
    out = round_close_doc.close({
        "patches": [{"file": str(doc), "old": "alpha", "new": "ALPHA"}],
        "regen": [[sys.executable, "-c", "print('ok')"]],
    })
    assert out["ok"] is True and out["regen_rcs"] == [0]
    assert doc.read_text() == "ALPHA\nbeta\n"


def test_round_close_doc_aborts_without_partial_write(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("one\ntwo\n")
    out = round_close_doc.close({"patches": [
        {"file": str(doc), "old": "one", "new": "1"},
        {"file": str(doc), "old": "missing", "new": "x"},
    ]})
    assert out["ok"] is False and out["step"] == "patches"
    assert doc.read_text() == "one\ntwo\n"


def test_round_close_doc_regen_failure(tmp_path):
    out = round_close_doc.close({
        "patches": [], "regen": [[sys.executable, "-c", "import sys; sys.exit(3)"]]})
    assert out["ok"] is False and out["regen_rcs"] == [3]


# --- 5) ui_round ------------------------------------------------------
def test_ui_round_edits_and_digest(tmp_path):
    js = tmp_path / "ui.js"
    js.write_text("const a = 1;\nfunction b() { return 2; }\n")
    digest = tmp_path / "digest.jsonl"
    out = ui_round.run_ui_round(
        {"file": str(js), "edits": [{"old": "const a = 1;", "new": "const a = 42;"}],
         "threads": "next: test"}, digest_path=digest)
    assert out["ok"] is True, out
    assert "const a = 42;" in js.read_text()
    assert digest.exists()
    assert [s["step"] for s in out["steps"]] == ["skeleton", "edits", "node_check", "round_digest"]


def test_ui_round_smoke_step_mocked(tmp_path, monkeypatch):
    js = tmp_path / "ui2.js"
    js.write_text("const a = 1;\n")
    monkeypatch.setattr(ui_round, "run_smoke", lambda probes: (True, "mocked"))
    out = ui_round.run_ui_round(
        {"file": str(js), "edits": [{"old": "const a = 1;", "new": "const a = 2;"}],
         "smoke_probes": [{"method": "GET", "path": "/x"}]},
        digest_path=tmp_path / "d.jsonl")
    assert out["ok"] is True
    assert any(s["step"] == "server_smoke" and s["detail"] == "mocked" for s in out["steps"])


def test_ui_round_edit_mismatch_aborts(tmp_path):
    js = tmp_path / "ui3.js"
    js.write_text("const a = 1;\n")
    out = ui_round.run_ui_round({"file": str(js), "edits": [{"old": "nope", "new": "x"}]},
                                digest_path=tmp_path / "d.jsonl")
    assert out["ok"] is False and out["failed"] == "edits"
    assert js.read_text() == "const a = 1;\n"


# --- 6) backtest_stats variant rendering -------------------------------
def test_backtest_stats_variant_and_trial2_lines():
    variant = {"ts": "t", "trial_type": "variant", "params_sha": "00412a86",
               "results": {"be1r": {"P5": {"n": 12425, "exp_net46": 3.5864, "placebo_p": 0.0099}},
                           "partial": {"P5": {"n": 12425, "exp_net46": 5.9348, "placebo_p": 0.0099}}}}
    trial2 = {"trial_type": "trial2", "params_sha": "bfbb82f1",
              "results": {"P5": {"n": 902, "exp_net46": -30.9216, "pass": False}}}
    text = backtest_stats.render([variant, trial2])
    assert "be1r:P5 n=12425 exp=3.5864 p=0.0099" in text
    assert "partial:P5 n=12425 exp=5.9348" in text
    assert "P5 n=902 exp=-30.9216" in text
    assert "n=?" not in text and "exp=?" not in text
