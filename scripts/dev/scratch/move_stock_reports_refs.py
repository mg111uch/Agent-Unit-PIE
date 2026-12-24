"""One-shot ref sweep after moving 11 stock_analyser reports into the run dir.

Explicit per-file replacements only (printed with counts). The moved reports
now live in batch_authoring/runs/stock_strategy_2026-12-22/; kept files and
live code that cite them are updated here. Historical citations are untouched.

    conda run -n myenv python scripts/dev/scratch/move_stock_reports_refs.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = "batch_authoring/runs/stock_strategy_2026-12-22"
CONFIG = "batch_authoring/module_questions/stock_analyser_strategy.json"

# (file, old text, new text, label)
REPLACEMENTS = [
    ("system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md",
     "PAPER_TRADING_AND_BACKTEST_PLAN.md",
     f"{RUN}/PAPER_TRADING_AND_BACKTEST_PLAN.md", "paper-plan path"),
    ("system_devpt_reports/stock_analyser/README.md",
     "PAPER_TRADING_AND_BACKTEST_PLAN.md",
     f"{RUN}/PAPER_TRADING_AND_BACKTEST_PLAN.md", "paper-plan path"),
    ("system_devpt_reports/stock_analyser/README.md",
     "FRONTEND_MANUAL_TRADING.md",
     f"{RUN}/FRONTEND_MANUAL_TRADING.md", "frontend-manual path"),
    ("system_devpt_reports/stock_analyser/status.md",
     "PAPER_TRADING_AND_BACKTEST_PLAN.md",
     f"{RUN}/PAPER_TRADING_AND_BACKTEST_PLAN.md", "paper-plan path"),
    ("codebase/modules/stock_analyser/research/pattern_trial2.py",
     "C_TRIAL_CRITIQUE.md", f"{RUN}/C_TRIAL_CRITIQUE.md", "docstring citation"),
    (f"{RUN}/C_2MO_STRATEGY_PROMPT.md",
     "system_devpt_reports/stock_analyser/council_packet_2mo_strategy.md",
     f"{RUN}/council_packet_2mo_strategy.md", "packet path"),
    ("scripts/dev/scratch/build_c_packet.py",
     "system_devpt_reports/stock_analyser/council_packet_2mo_strategy.md",
     f"{RUN}/council_packet_2mo_strategy.md", "OUT path"),
    ("scripts/dev/scratch/build_c_packet.py",
     "system_devpt_reports/stock_analyser/PAPER_TRADING_AND_BACKTEST_PLAN.md",
     f"{RUN}/PAPER_TRADING_AND_BACKTEST_PLAN.md", "PAPER read path"),
]

# Report filenames retired from the config's name-only manifest by the move.
# The kept names (README.md, TIMELINE_USAGE.md, filter_verdicts_dump.md,
# roadmap.md, status.md) stay.
RETIRED_NAME_ONLY = [
    "C_2MO_STRATEGY_PROMPT.md",
    "C_Review.md",
    "C_TRIAL_CRITIQUE.md",
    "FRONTEND_MANUAL_TRADING.md",
    "IMPROVEMENT_SUGGESTIONS_2026-12-20.md",
    "PAPER_TRADING_AND_BACKTEST_PLAN.md",
    "PlanFixes3.md",
    "REPLAY_SESSION_124_125_REPORT.md",
    "REPLAY_SESSION_125_126_REPORT.md",
    "council_packet_2mo_strategy.md",
]


def apply(path: str, old: str, new: str, label: str) -> int:
    p = ROOT / path
    if not p.is_file():
        print(f"MISSING  {path}")
        return 0
    text = p.read_text(encoding="utf-8")
    n = text.count(old)
    if n:
        p.write_text(text.replace(old, new), encoding="utf-8")
    print(f"{n:3d}  {path}  [{label}]")
    return n


def main() -> int:
    total = 0
    for path, old, new, label in REPLACEMENTS:
        total += apply(path, old, new, label)

    cfg = ROOT / CONFIG
    text = cfg.read_text(encoding="utf-8")
    for name in RETIRED_NAME_ONLY:
        line = f'      "{name}",\n'
        n = text.count(line)
        text = text.replace(line, "")
        total += n
        print(f"{n:3d}  {CONFIG}  [drop name_only {name}]")
    cfg.write_text(text, encoding="utf-8")

    print(f"total replacements: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
