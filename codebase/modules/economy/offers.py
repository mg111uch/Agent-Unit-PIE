"""H75 offer productization: per-SKU packs, deliverable specs, pilot kit.

Single source for the three pilot SKUs (D5): every number traces to a
service template field, a delivery.py margin/capacity model, or a
qc.py policy constant, and is labelled PROPOSED until a human fills
``human_inputs.json`` (readiness flips only from that file — offers
never write it). Pure functions plus scratch assembly via
``assembly.build``; nothing is sent, contacted, or charged here.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Optional, Sequence

from modules.economy import assembly, delivery, qc, revenue
from modules.economy.service_templates import MARGIN_TARGET, SEEDS, get_template, quote

STATUS = "PROPOSED"
COUNSEL_NOTE = "counsel/legal sign-off (D2) pending — sink-only until then"
MANUAL_NOTE = "manual-delivery pilot (D10); a human sends and invoices"
OPT_OUT_LINE = ("If you do not want to hear from us again, reply saying "
                "'opt out' and we will not contact you again.")
NOT_SENT_NOTE = "Draft proposal — nothing has been sent or contacted."

SKU_RECORDS: Dict[str, int] = {
    "supplier_discovery_100": 100,
    "price_collection_50": 50,
    "catalogue_cleaning_100": 100,
}

DELIVERABLE_SPECS: Dict[str, Dict[str, Any]] = {
    "supplier_discovery_100": {
        "columns": ["record_id", "name", "capability", "location", "moq",
                    "lead_time", "confidence", "source"],
        "methodology": "Supplier rows verified by capability/contact evidence; "
                       "every row carries confidence and its source link.",
    },
    "price_collection_50": {
        "columns": ["record_id", "name", "value", "confidence", "source"],
        "methodology": "Prices collected with shop/source evidence per row; "
                       "value is the observed price, source is its evidence.",
    },
    "catalogue_cleaning_100": {
        "columns": ["record_id", "name", "category", "specification",
                    "issues_found", "confidence", "source"],
        "methodology": "Fields normalised and duplicates merged; issues_found "
                       "flags missing/inconsistent source fields, never invents them.",
    },
}

_QC_PRIMITIVES = [
    "blind twins (qc.plan)", "gold records (qc.inject_gold/score_gold)",
    "spot-check sample (qc.spotcheck)", "consensus (qc.consensus)",
    "SLA verdict (qc.evaluate)",
]


def _budgets(t: Dict[str, Any], cost: float) -> List[float]:
    n = max(1, len(t.get("worker_tasks") or [1]))
    return [round(cost / n, 2) for _ in t["worker_tasks"]]


def qc_plan_for(sku: str) -> Dict[str, Any]:
    """Per-SKU QC plan mapped onto qc.py primitives; thresholds PROPOSED."""
    if sku not in SKU_RECORDS:
        raise ValueError(f"unknown SKU '{sku}'")
    p = qc.policy()
    return {
        "sku": sku,
        "status": STATUS,
        "primitives": list(_QC_PRIMITIVES),
        "sampling": {"duplicate_ratio": p["duplicate_ratio"],
                     "gold_ratio": p["gold_ratio"],
                     "spotcheck_ratio": p["spotcheck_ratio"]},
        "min_accuracy": p["sla_accuracy"],
        "thresholds_status": STATUS,
        "redo_rule": ("disputed/unverified rows are reworked and re-checked "
                      "once before delivery; if gold accuracy is still below "
                      "SLA after the redo, the refund ladder applies"),
        "refund_rule": ("unknown accuracy: hold payment until gold set is scored; "
                        "at/above SLA: no refund; 75% to below SLA: 50% refund; "
                        "below 75%: 100% refund (qc.evaluate)"),
        "readiness_needs": ["qc_thresholds", "refund_policy"],
    }


def offer_pack(sku: str) -> Dict[str, Any]:
    """One SKU offer pack: outcome, scope, deadline, quote basis, QC, refund."""
    t = get_template(sku)
    d = t.__dict__
    records = SKU_RECORDS[sku]
    q = quote(t)
    cap = delivery.capacity_plan(records)
    budgets = _budgets(d, q["cost"])
    margin = delivery.check_margin(q["price"], budgets)
    per = delivery.cost_per_verified_record(
        records, payouts=budgets, qc_hours=cap["qc_hours"])
    floor_total = (round(per["price_floor"] * records, 2)
                   if per["price_floor"] else None)
    qc_plan = qc_plan_for(sku)
    return {
        "sku": sku,
        "status": STATUS,
        "outcome": t.objective,
        "deliverable": t.deliverable,
        "scope": {"records": records, "workflow": list(t.workflow),
                  "worker_tasks": [dict(w) for w in t.worker_tasks],
                  "required_capabilities": list(t.required_capabilities)},
        "deadline": {"est_days": t.est_days,
                     "proposed_deadline_days": max(t.est_days, cap["total_days"]),
                     "status": STATUS},
        "quote_basis": {
            "status": STATUS,
            "currency": "INR",
            "est_cost_inr": q["cost"],
            "executor_mix": ("agent-first execution, human QC only "
                             f"(capacity bottleneck: {cap['bottleneck']}; "
                             f"qc_hours={cap['qc_hours']})"),
            "task_budgets_inr": budgets,
            "margin_target": MARGIN_TARGET,
            "margin_check": margin,
            "cost_per_verified_record_inr": per["cost_per_verified_record"],
            "price_range_inr": [floor_total, q["price"]],
            "template_quote_inr": q["price"],
        },
        "acceptance_criteria": [
            t.verification,
            f"gold accuracy >= {qc_plan['min_accuracy']} (PROPOSED)",
            "every delivered row carries confidence and source",
        ],
        "qc_plan": qc_plan,
        "refund_redo_rule": {"redo": qc_plan["redo_rule"],
                             "refund": qc_plan["refund_rule"]},
        "data_handling_note": ("customer data is used only for this order; rows "
                               "without a source are excluded; no outreach is "
                               "made from deliverable data"),
        "human_inputs_needed": ["qc_thresholds", "refund_policy",
                                "delivery_capacity"],
    }


def all_packs() -> List[Dict[str, Any]]:
    return [offer_pack(t.name) for t in SEEDS]


def deliverable_spec(sku: str) -> Dict[str, Any]:
    if sku not in DELIVERABLE_SPECS:
        raise ValueError(f"unknown SKU '{sku}'")
    spec = dict(DELIVERABLE_SPECS[sku])
    spec.update({"sku": sku, "status": STATUS,
                 "qc_policy": qc.policy()})
    return spec


def assemble_sku(sku: str, records: Iterable[Dict[str, Any]], outdir: Any,
                 qc_report: Optional[Dict[str, Any]] = None,
                 limits: Sequence[str] = ()) -> Dict[str, Any]:
    """Evidence-checked assembly (assembly.build); fails closed on bad rows."""
    spec = deliverable_spec(sku)
    rows = list(records)
    if not rows:
        raise ValueError("no records to assemble")
    for r in rows:
        if r.get("confidence") in ("", None) or not (
                r.get("source") or r.get("evidence")):
            raise ValueError("every row needs confidence and source/evidence")
    return assembly.build(rows, outdir, project=sku,
                          columns=spec["columns"], qc_report=qc_report,
                          limits=[spec["methodology"], *limits])


def prospect_fit(prospects: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Map prospects to a SKU by problem text (a fit map, not a contact list).

    Keyword order matters: catalogue problems go to the cleaning SKU here
    (revenue_job.TEMPLATE_FOR keeps its legacy price-collection mapping).
    Unmapped prospects are reported, never silently dropped.
    """
    fits, counts = [], {"unmapped": 0}
    for p in prospects:
        problem = str(p.get("problem") or "").lower()
        if any(k in problem for k in ("catalogue", "catalog", "cleaning")):
            sku, why = "catalogue_cleaning_100", "catalogue/data-cleaning problem"
        elif "supplier" in problem:
            sku, why = "supplier_discovery_100", "supplier problem (TEMPLATE_FOR)"
        elif "price" in problem or "lead list" in problem:
            sku, why = "price_collection_50", "price/lead problem (TEMPLATE_FOR)"
        else:
            sku, why = None, "no SKU matches problem text; human scoping needed"
        key = sku or "unmapped"
        counts[key] = counts.get(key, 0) + 1
        fits.append({"company": p.get("company", ""), "problem": p.get("problem", ""),
                     "sku": sku, "reason": why})
    return {"fits": fits, "counts": counts}


def pricing_experiments() -> List[Dict[str, Any]]:
    """<=3 hypothesis-tier experiments; arms derive from offer-pack ranges."""
    sup = offer_pack("supplier_discovery_100")["quote_basis"]
    low, high = sup["price_range_inr"]
    days = offer_pack("supplier_discovery_100")["deadline"]["proposed_deadline_days"]

    def exp(name: str, hyp: str, a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
        return {"name": name, "hypothesis": hyp,
                "status": STATUS, "label": "hypothesis-tier (small-N)",
                "claim_strength": "HYPOTHESIS",
                "arms": {"A": a, "B": b},
                "min_trials_total": revenue.MIN_TRIALS,
                "stop_rule": (f"inconclusive below {revenue.MIN_TRIALS} total "
                              "trials (revenue.ab_test); stop at min-N or pilot "
                              "close; never promote past HYPOTHESIS on this alone"),
                "evaluate_with": "modules.economy.revenue.ab_test"}

    return [
        exp("price_anchor_supplier100",
            "a lower anchored price wins more pilots than the target-margin price",
            {"sent": 0, "won": 0, "price_inr": high},
            {"sent": 0, "won": 0, "price_inr": low}),
        exp("scope_size_supplier",
            "a 50-record half-scope at half price wins as often as 100 records",
            {"sent": 0, "won": 0, "records": 100, "price_inr": high},
            {"sent": 0, "won": 0, "records": 50, "price_inr": round(high / 2, 2)}),
        exp("delivery_time_supplier100",
            "a faster proposed deadline wins more pilots at the same price",
            {"sent": 0, "won": 0, "deadline_days": days, "price_inr": high},
            {"sent": 0, "won": 0, "deadline_days": math.ceil(days / 2),
             "price_inr": high}),
    ]


def _offer_sheet(pack: Dict[str, Any]) -> str:
    qb, qc_plan = pack["quote_basis"], pack["qc_plan"]
    lo, hi = qb["price_range_inr"]
    lines = [
        f"# Offer — {pack['sku']} (draft, PROPOSED)", "",
        f"**Outcome:** {pack['outcome']}.", f"**You receive:** {pack['deliverable']}.",
        f"**Scope:** {pack['scope']['records']} records; " +
        "; ".join(pack["scope"]["workflow"]) + ".",
        f"**Deadline (proposed):** {pack['deadline']['proposed_deadline_days']} days "
        f"(template estimate {pack['deadline']['est_days']} days).",
        f"**Price (proposed range, INR):** ₹{lo:,.0f}–₹{hi:,.0f} — cost basis "
        f"₹{qb['est_cost_inr']:,.0f}, {qb['executor_mix']}.",
        f"**Acceptance:** " + "; ".join(pack["acceptance_criteria"]) + ".",
        f"**QC plan:** blind-duplicate {qc_plan['sampling']['duplicate_ratio']:.0%}, "
        f"gold records {qc_plan['sampling']['gold_ratio']:.0%}, spot-check "
        f"{qc_plan['sampling']['spotcheck_ratio']:.0%}; minimum gold accuracy "
        f"{qc_plan['min_accuracy']:.0%} (PROPOSED until human inputs are filled).",
        f"**If QC misses:** {pack['refund_redo_rule']['redo']}; "
        f"{pack['refund_redo_rule']['refund']}.",
        f"**Data handling:** {pack['data_handling_note']}.", "",
        f"> {OPT_OUT_LINE}", f"> {COUNSEL_NOTE}.", f"> {MANUAL_NOTE}.",
        f"> {NOT_SENT_NOTE} Prices/thresholds bind only when the human owner "
        "fills human_inputs.json.", "",
    ]
    return "\n".join(lines)


def pilot_kit_documents() -> Dict[str, str]:
    """All pilot-kit docs, generated from the same packs (single source)."""
    docs: Dict[str, str] = {f"offer_sheet_{p['sku']}.md": _offer_sheet(p)
                            for p in all_packs()}
    docs["sender_checklist.md"] = "\n".join([
        "# Sender checklist (human sender only)", "",
        "- [ ] Read the offer sheet; edit wording/prices before any use.",
        "- [ ] human_inputs.json sender/capacity/QC/refund fields still "
            "outstanding? Do not promise them until filled.",
        f"- [ ] {COUNSEL_NOTE}.", f"- [ ] {MANUAL_NOTE}.",
        "- [ ] Every factual claim traces to the pack or the prospect evidence; "
            "no invented customers, results, or numbers.",
        f"- [ ] Include the opt-out line verbatim: {OPT_OUT_LINE}",
        "- [ ] Opt-out wins: after an opt-out, record it (pilot ledger) and "
            "stop — no further drafts or events for that lead.",
        "- [ ] Nothing has been sent by this system; record human-sent "
            "events yourself (see first_pilot_runbook.md).", "",
    ])
    docs["delivery_checklist.md"] = "\n".join([
        "# Delivery checklist", "",
        "- [ ] Confirm scope/records against the offer pack.",
        "- [ ] Run QC plan: blind twins, gold set, spot-check (qc.py).",
        "- [ ] Every row has confidence + source; assemble with "
            "offers.assemble_sku (fails closed otherwise).",
        "- [ ] Attach methodology note; apply redo/refund rule on SLA miss.",
        "- [ ] Human issues manual invoice (no escrow); record payment "
            "reference in the pilot ledger.", "",
    ])
    docs["manual_invoice_template.md"] = "\n".join([
        "# Manual invoice (template — fill in by hand)", "",
        "| Field | Value |", "|---|---|",
        "| Invoice no. | |", "| Date | |", "| Customer | |",
        "| SKU / scope | |", "| Agreed price (INR) | |",
        "| Payment channel/reference (filled after receipt) | |",
        "| Manual delivery (D10); no escrow, no card data | |", "",
        f"{COUNSEL_NOTE}. {NOT_SENT_NOTE}", "",
    ])
    docs["post_pilot_learning_form.md"] = "\n".join([
        "# Post-pilot learning form (n=1 — hypothesis only)", "",
        "- Offer/SKU sent (human):", "- Outcome (won/lost/opt-out):",
        "- What the customer valued:", "- What took longest:",
        "- QC accuracy + SLA verdict:", "- Price/deadline actually agreed:",
        "- Lesson (record via pilot ledger `learn`):", "",
    ])
    exps = pricing_experiments()
    docs["pricing_experiments.md"] = "\n".join(
        ["# Pricing experiments (hypothesis-tier, small-N)", ""] +
        [f"- **{e['name']}** — {e['hypothesis']} Arms: {e['arms']}. "
         f"Min-N: {e['min_trials_total']} total. Stop: {e['stop_rule']}"
         for e in exps] + [""])
    return docs


def summary() -> Dict[str, Any]:
    packs = all_packs()
    return {"offers_ready": len(packs),
            "skus": [p["sku"] for p in packs],
            "qc_defined": True, "qc_status": STATUS,
            "experiments": len(pricing_experiments()),
            "human_inputs_outstanding": ["qc_thresholds", "refund_policy",
                                         "delivery_capacity"]}
