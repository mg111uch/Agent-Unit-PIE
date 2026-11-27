"""H29 city calibration, open flows, backcast and entry criteria.

    conda run -n myenv python scripts/sim/engine/h29_city.py
    conda run -n myenv python scripts/sim/engine/h29_city.py --no-write

Writes `data/reports/h29_{city_calibration,transfer,g5_calibrated,
transformation,governors,entry_criteria}.json`. No gate is retuned and no
engine default moves; the results are `MECHANISTIC_SCENARIO`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402
from modules.simulators.popula_dyn.ext import (  # noqa: E402
    initialize, packs, transformation)
from modules.simulators.popula_dyn.ext.calibration import city  # noqa: E402
from modules.simulators.popula_dyn.ext.calibration import ensemble  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import accounts, world_share  # noqa
from modules.simulators.popula_dyn.ext.gates import g5_backcast  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import data as gdata  # noqa: E402
from modules.simulators.popula_dyn.ext.governance import entry  # noqa: E402
from modules.simulators.popula_dyn.ext.shocks import library, stress  # noqa: E402

REPORTS = ROOT / "data" / "reports"
CITIES = ("delhi_ua", "kanpur_ua")


def _write(name: str, doc: dict, no_write: bool) -> None:
    if not no_write:
        REPORTS.mkdir(parents=True, exist_ok=True)
        (REPORTS / name).write_text(
            json.dumps(doc, indent=1, default=float) + "\n")
    print(f"[h29] {name}: {len(json.dumps(doc))} bytes"
          + (" (dry run)" if no_write else ""))


def _load(name: str) -> dict:
    path = REPORTS / name
    return json.loads(path.read_text()) if path.is_file() else {}


def _calibrated_g5(values: dict, held_out: list | None = None) -> dict:
    report = gdata.backcast_report()
    body = (report.get("fields") or {}).get("population") or {}
    pop_rows = gdata.delhi("population")
    pop = {int(r["year"]): float(r["value"]) for r in pop_rows if r.get("value")}
    area_row = gdata.city("delhi_ua") or {}
    if not pop or not area_row.get("area_km2"):
        return {"status": "unavailable", "reason": "Delhi series or area absent"}
    all_segs = [{"cutoffs": seg.get("cutoffs") or []}
                for seg in body.get("segments") or []]
    held = set(int(y) for y in (held_out or []))
    held_segs = [{"cutoffs": [c for c in seg.get("cutoffs") or []
                              if int(c["cutoff"]) in held]}
                 for seg in body.get("segments") or []]
    overrides = {k: float(v[0]) for k, v in values.items()}
    area = float(area_row["area_km2"])
    full = g5_backcast._score_field("population", pop_rows, pop, area,
                                    all_segs, overrides=overrides)
    withheld = (g5_backcast._score_field("population", pop_rows, pop, area,
                                         held_segs, overrides=overrides)
                if held else None)
    scored = withheld or full
    return {"status": scored["status"], "n": scored["n"],
            "engine_mape": scored["engine_mape"],
            "baseline_mape": scored["baseline_mape"],
            "calibrated_mape": scored["engine_mape"],
            "all_origins_mape": full["engine_mape"],
            "all_origins_n": full["n"],
            "held_out_cutoffs": sorted(held),
            "cutoffs": scored["cutoffs"],
            "parameters": overrides,
            "note": "score is the held-out-origin MAPE only; fitted origins "
                    "are reported in all_origins_mape, never used for the "
                    "entry-criteria comparison"}


def _world_share(city: str, start: dict, multiple: float) -> dict:
    conn = accounts.connect(accounts.db_path())
    world = world_share.world(conn, 2023)
    growth = world_share.observed_growth(conn, world_share.OUTPUT)
    out0 = (start.get("variables") or {}).get("output") or {}
    focal0 = out0.get("value")
    cagr = float((growth.get("output") or {}).get("cagr") or 0.0)
    world0 = world.get("gdp_musd")
    world_end = world0 * (1.0 + cagr) ** 50 if world0 else None
    return {"start_output": focal0, "final_multiple": multiple,
            "world_output_2023": world0, "world_cagr": cagr,
            "share_start": (focal0 / world0 if focal0 and world0 else None),
            "share_end": ((focal0 * multiple / world_end)
                          if focal0 and world_end else None),
            "truth": "derived"}


def _transformation(values: dict) -> dict:
    out = {}
    for city_id in CITIES:
        cfg = city_mod_config(city_id, values)
        result = transformation.TransformationModel(
            cfg, dict(cfg.get("params") or {}), policy="balanced").run()
        mult = float(__import__("numpy").asarray(
            result["final_multiple"], float)[0])
        start = initialize.init_from_vault(city_id, 2011)
        out[city_id] = {
            "final_multiple": mult,
            "population_ratio": float(__import__("numpy").asarray(
                result["final_population"], float)[0]
                / max(__import__("numpy").asarray(
                    result["population_decomposition"]["initial"],
                    float)[0], 1e-12)),
            "dual_pass_100x": bool(__import__("numpy").asarray(
                result["dual_pass_100x"], bool)[0]),
            "dual_pass_1000x": bool(__import__("numpy").asarray(
                result["dual_pass_1000x"], bool)[0]),
            "world_share": _world_share(city_id, start, mult),
            "shocks": result.get("shocks"),
            "open_city": result.get("open_city"),
            "identity": result["population_decomposition"].get(
                "cohort_identity_residual"),
        }
    return {"label": "MECHANISTIC_SCENARIO", "horizon_years": 50,
            "gate_stamp": (_load("gates.json").get("stamp") or {}).get(
                "gates_passed"),
            "supersedes": ["h18", "h22", "h23", "h25", "h26", "h27 city rows"],
            "cities": out}


def city_mod_config(city_id: str, values: dict) -> dict:
    """Calibrated urban config with open-city flows and observed start."""
    cfg = city._config(city_id, 2011, 50, 1)
    cfg["meta"]["city"] = city_id
    cfg["open_city_mode"] = "open"
    cfg["open_city"] = {"capital_inflow_share": 0.05, "trade_share": 0.0}
    cfg["params"] = {**dict(cfg.get("params") or {}),
                     **{k: float(v[0]) for k, v in values.items()}}
    cfg["scenarios"] = 1
    return cfg


def _governors() -> dict:
    posterior = ROOT / "codebase" / "modules" / "simulators" / "popula_dyn" \
        / "ext" / "calibration" / "posterior.json"
    if not posterior.is_file():
        return {"status": "unavailable", "reason": "no posterior.json"}
    doc = json.loads(posterior.read_text())
    values = doc.get("values") or {}
    median = {k: float(v["median"]) for k, v in values.items()
              if isinstance(v, dict) and "median" in v}
    cfg, _ = packs.build("urban")
    cfg["params"] = {**dict(cfg.get("params") or {}), **median}
    calibration = library.report().get("calibration") or {}
    out = stress.governors(cfg, calibration=calibration, horizon=30, seed=23)
    out["base"] = "calibrated ensemble medians (30 active params)"
    out["horizon_years"] = 30
    return out


def gaps(cal: dict, transfer: dict, criteria: dict) -> list:
    return [
        model_gaps.entry(
            "h29_transfer_unscorable", "city",
            "Kanpur has one observed population point (2011), so the "
            "Delhi-to-Kanpur transfer cannot be scored on held-out data",
            {"transfer": transfer}, status="blocked", source="H29 task 3",
            action="supply post-2011 Kanpur observations before claiming a "
                   "transfer result"),
        model_gaps.entry(
            "h29_city_sample_size", "city",
            "city calibration has only two held-out population points in "
            "total; decennial census rows are coarse and 2012-2025 rows are "
            "derived, not independent",
            {"effective_sample_size": cal.get("effective_sample_size")},
            status="documented", source="H29 task 2",
            action="do not treat the fitted city parameters as identified "
                   "without more observed city years"),
        model_gaps.entry(
            "h29_entry_criteria", "governance",
            "entry criteria for agents and governance fail: "
            + ", ".join(r["id"] for r in criteria.get("criteria", [])
                        if not r["pass"]),
            {"criteria": criteria.get("criteria")}, status="open",
            source="H29 task 6",
            action="do not start gated modules; resolve the failed criteria"),
    ]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--gaps", action="store_true")
    ap.add_argument("--skip-governors", action="store_true")
    args = ap.parse_args(argv)

    cal = city.fit(n=96)
    _write("h29_city_calibration.json", cal, args.no_write)
    transfer = city.transfer(cal.get("values", {}))
    _write("h29_transfer.json", transfer, args.no_write)
    g5 = _calibrated_g5(cal.get("values", {}),
                        cal.get("held_out_cutoffs"))
    _write("h29_g5_calibrated.json", g5, args.no_write)
    paths = _transformation(cal.get("values", {}))
    _write("h29_transformation.json", paths, args.no_write)
    gov = {} if args.skip_governors else _governors()
    if gov:
        _write("h29_governors.json", gov, args.no_write)
    criteria = entry.check(g5=g5, governor_doc=gov or None)
    _write("h29_entry_criteria.json", criteria, args.no_write)
    if args.gaps and not args.no_write:
        model_gaps.write(gaps(cal, transfer, criteria),
                         REPORTS / "model_gaps.json")
    print(f"[h29] entry criteria: {criteria['pass_count']}/"
          f"{criteria['total']}; start_allowed={criteria['start_allowed']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
