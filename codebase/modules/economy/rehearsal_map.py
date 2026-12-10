"""H54 rehearsal boundary map: every H48 step -> process, store, boundary, stub.

Machine-readable truth for the State Brief and the cross-process harness.
`boundary` is True only when the step crosses a real OS-process boundary over
the network. `stub` names what the in-process rehearsal fakes; every stub says
what it does **not** prove. The map is descriptive — nothing here runs anything.
"""
from __future__ import annotations

from typing import Any, Dict, List

PIE = "PIE in-process"
ASGI = "PIE in-process (ASGI TestClient)"
FF = "FireFlow backend (process)"
ECON = "economy.db"
KERNEL = "kernel.db"
NONE = "none"
FILE = "scratch file"

# step, process, store, crosses process?, stub, does-not-prove
_COMMON = [
    ("prospect", PIE, ECON, False, "", ""),
    ("rank", PIE, NONE, False, "", ""),
    ("draft", PIE, NONE, False, "", ""),
    ("approve", PIE, ECON, False, "", ""),
    ("send", PIE, NONE, False, "sink transport",
     "real provider delivery, bounce handling, legal send constraints"),
    ("reply", PIE, NONE, False, "synthetic reply text",
     "inbound webhook delivery and provider signature checks"),
    ("capacity", PIE, ECON, False, "", ""),
    ("deliver", PIE, f"{ECON} + {FILE}", False, "", ""),
    ("qc", PIE, NONE, False, "", ""),
    ("payment", PIE, ECON, False, "PIE-side ledger only",
     "FireFlow authoritative ledger, money plane, kill switch, daily cap"),
    ("outbox", PIE, f"{ECON} + {KERNEL}", False,
     "in-memory fetcher (no HTTP, no FireFlow outbox row)",
     "real /api/pie/events pull+ack, outbox durability, cross-process dedup"),
    ("funnel", PIE, NONE, False, "synthetic ff payload",
     "FireFlow /api/metrics/funnel truth"),
    ("refund", PIE, ECON, False, "", ""),
]

_VARIANT_EXTRA = {
    "platform": [
        ("proposal", PIE, ECON, False, "", ""),
        ("accept_http", ASGI, ECON, False, "ASGI TestClient (no socket)",
         "real HTTP server, auth middleware over the wire, teardown"),
        ("download", ASGI, f"{ECON} + {FILE}", False,
         "ASGI TestClient (no socket)", "real HTTP range/stream behaviour"),
    ],
    "manual": [
        ("proposal", PIE, ECON, False, "attestation insert",
         "portal token lifecycle (manual path has no link by design)"),
        ("accept_http", PIE, ECON, False, "recorded attestation",
         "customer HTTP consent over the wire"),
        ("download", PIE, f"{FILE}", False, "manual attach check",
         "portal download authorisation"),
    ],
}

_ORDER = ["prospect", "rank", "draft", "approve", "send", "reply", "proposal",
          "accept_http", "capacity", "deliver", "qc", "download", "payment",
          "outbox", "funnel", "refund"]


def steps(variant: str) -> List[Dict[str, Any]]:
    rows = {name: (proc, store, boundary, stub, gap)
            for name, proc, store, boundary, stub, gap in
            _COMMON + _VARIANT_EXTRA[variant]}
    out = []
    for name in _ORDER:
        proc, store, boundary, stub, gap = rows[name]
        out.append({"step": name, "process": proc, "store": store,
                    "crosses_process": boundary, "stub": stub,
                    "does_not_prove": gap})
    return out


def map(variants=("platform", "manual")) -> Dict[str, Any]:
    all_steps = {v: steps(v) for v in variants}
    flat = [s for v in variants for s in all_steps[v]]
    return {"schema": "rehearsal_boundary/1", "variants": all_steps,
            "summary": {
                "steps": len(flat),
                "cross_process": sum(1 for s in flat if s["crosses_process"]),
                "stubbed": sum(1 for s in flat if s["stub"]),
                "in_process": sum(1 for s in flat if not s["crosses_process"]),
            }}


def render(data: Dict[str, Any] | None = None) -> str:
    data = data or map()
    lines = ["# Rehearsal boundary map", "",
             "| Variant | Step | Process | Store | Crosses process | Stub | Does not prove |",
             "|---|---|---|---|---|---|---|"]
    for variant, rows in data["variants"].items():
        for s in rows:
            lines.append(f"| {variant} | {s['step']} | {s['process']} | "
                         f"{s['store']} | {s['crosses_process']} | "
                         f"{s['stub'] or '—'} | {s['does_not_prove'] or '—'} |")
    m = data["summary"]
    lines += ["", f"fidelity: {m['cross_process']} of {m['steps']} steps "
                  f"cross-process; {m['stubbed']} stubbed; "
                  f"{m['in_process']} in-process"]
    return "\n".join(lines)
