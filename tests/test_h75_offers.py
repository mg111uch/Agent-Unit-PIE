"""H75: offer productization — templates, packs, QC, kit, readiness."""
import csv
import re
from dataclasses import asdict

from modules.economy import offers, qc, readiness, revenue
from modules.economy.revenue_job import SEEDS, TEMPLATE_FOR
from modules.economy.service_templates import SEEDS as TEMPLATES, get_template, quote, validate_template


def _no_inputs(monkeypatch, tmp_path):
    monkeypatch.setenv("PIE_HUMAN_INPUTS", str(tmp_path / "absent.json"))
    monkeypatch.setenv("PIE_PILOT_CONFIG", str(tmp_path / "absent2.json"))


def test_third_template_validates_and_quotes():
    t = get_template("catalogue_cleaning_100")
    assert validate_template(asdict(t)) is not None
    assert len(TEMPLATES) == 3
    q = quote(t)
    assert q["margin"] == 0.4 and q["price"] > q["cost"] > 0


def test_offer_packs_complete():
    packs = offers.all_packs()
    assert [p["sku"] for p in packs] == [t.name for t in TEMPLATES]
    for p in packs:
        assert p["status"] == "PROPOSED"
        assert p["outcome"] and p["deliverable"]
        assert p["scope"]["records"] == offers.SKU_RECORDS[p["sku"]]
        assert p["scope"]["worker_tasks"]
        assert p["deadline"]["proposed_deadline_days"] >= p["deadline"]["est_days"]
        assert p["acceptance_criteria"]
        assert p["qc_plan"]["primitives"]
        assert "50%" in p["refund_redo_rule"]["refund"]
        assert p["quote_basis"]["price_range_inr"][0] <= p["quote_basis"]["price_range_inr"][1]


def test_margin_gate_passes_at_template_quote():
    for p in offers.all_packs():
        qb = p["quote_basis"]
        assert qb["margin_check"]["ok"], p["sku"]
        assert qb["margin_check"]["margin"] >= 0.10


def _records(sku):
    base = {"record_id": "rec_1", "confidence": 0.9, "source": "scratch-evidence"}
    fields = {
        "supplier_discovery_100": {"name": "Scratch Supplier", "capability": "machining",
                                   "location": "Kanpur", "moq": "10", "lead_time": "2w"},
        "price_collection_50": {"name": "Scratch Widget", "value": "100"},
        "catalogue_cleaning_100": {"name": "Scratch Part", "category": "fastener",
                                   "specification": "M6", "issues_found": "none"},
    }[sku]
    return [{**base, "fields": fields}]


def test_deliverable_assembly_all_skus(tmp_path):
    for sku in offers.SKU_RECORDS:
        out = offers.assemble_sku(sku, _records(sku), tmp_path / sku)
        cols = offers.deliverable_spec(sku)["columns"]
        assert out["rows"] == 1 and out["columns"][:len(cols)] == cols
        assert "confidence" in cols and "source" in cols
        with open(out["files"]["csv"], newline="", encoding="utf-8") as fh:
            row = next(csv.DictReader(fh))
        assert row["confidence"] and row["source"] == "scratch-evidence"


def test_assembly_fails_closed_without_evidence(tmp_path):
    bad = [{"record_id": "x", "fields": {"name": "n"}}]
    try:
        offers.assemble_sku("price_collection_50", bad, tmp_path)
        raise AssertionError("expected ValueError")
    except ValueError:
        pass


def test_qc_proposals_never_flip_readiness(monkeypatch, tmp_path):
    _no_inputs(monkeypatch, tmp_path)
    for p in offers.all_packs():
        assert p["qc_plan"]["thresholds_status"] == "PROPOSED"
        assert p["qc_plan"]["min_accuracy"] == qc.DEFAULT_SLA
    rep = readiness.compute()
    by_id = {i["id"]: i["status"] for i in rep["items"]}
    assert by_id["qc_thresholds"] == "UNKNOWN"
    assert by_id["refund_policy"] == "UNKNOWN"
    assert by_id["delivery_capacity"] == "UNKNOWN"


def test_experiments_registry():
    exps = offers.pricing_experiments()
    assert 1 <= len(exps) <= 3
    for e in exps:
        assert e["min_trials_total"] == revenue.MIN_TRIALS == 30
        assert e["stop_rule"] and e["label"] == "hypothesis-tier (small-N)"
        assert e["claim_strength"] == "HYPOTHESIS"
        assert set(e["arms"]) == {"A", "B"}
    small = revenue.ab_test("t", "h", {"sent": 5, "won": 5}, {"sent": 5, "won": 0})
    assert small["verdict"] == "inconclusive"


def test_pilot_kit_single_source_no_invented_claims():
    docs = offers.pilot_kit_documents()
    assert len(docs) == 8
    allowed_inr = set()
    for p in offers.all_packs():
        lo, hi = p["quote_basis"]["price_range_inr"]
        allowed_inr.update({f"{lo:,.0f}", f"{hi:,.0f}",
                            f"{p['quote_basis']['est_cost_inr']:,.0f}"})
        sheet = docs[f"offer_sheet_{p['sku']}.md"]
        for needle in ("opt out", "D2", "D10", "nothing has been sent", "PROPOSED"):
            assert needle.lower() in sheet.lower(), (p["sku"], needle)
    banned = ["trusted by", "case study", "guaranteed accuracy", "our clients",
              "testimonial", "results guaranteed"]
    for text in docs.values():
        for b in banned:
            assert b not in text.lower()
        for amount in re.findall(r"₹(\d{1,3}(?:,\d{3})+|\d+)", text):
            assert amount in allowed_inr, amount
    assert "opt-out wins" in docs["sender_checklist.md"].lower()
    assert "counsel" in docs["manual_invoice_template.md"].lower()


def test_nothing_sent_and_modes_untouched():
    import modules.economy.offers as m
    names = [n for n in dir(m) if n.startswith(("send", "charge", "contact"))]
    assert names == []
    for p in offers.all_packs():
        assert p["status"] == "PROPOSED"


def test_prospect_fit_counts_all_seeds():
    fit = offers.prospect_fit(SEEDS)
    assert sum(fit["counts"].values()) == 20
    assert fit["counts"]["supplier_discovery_100"] == 17
    assert fit["counts"]["catalogue_cleaning_100"] == 1
    assert fit["counts"]["price_collection_50"] == 1
    assert fit["counts"]["unmapped"] == 1
    assert "Kanpur Leather SME Exporters" in [
        f["company"] for f in fit["fits"] if f["sku"] is None]


def test_template_for_additive():
    assert TEMPLATE_FOR["supplier discovery"] == "supplier_discovery_100"
    assert TEMPLATE_FOR["product catalogue"] == "price_collection_50"
    assert TEMPLATE_FOR["catalogue cleaning"] == "catalogue_cleaning_100"
    assert TEMPLATE_FOR["data cleaning"] == "catalogue_cleaning_100"


def test_readiness_summary_offer_lines(monkeypatch, tmp_path):
    _no_inputs(monkeypatch, tmp_path)
    s = readiness.summary()
    assert s["offers_ready"] == 3
    assert len(s["offer_skus"]) == 3
    assert s["qc_defined_proposed"] is True
    assert {"qc_thresholds", "refund_policy", "delivery_capacity"} <= set(
        s["human_inputs_outstanding"])
    assert s["pilot_ready"] is False  # packs alone never enable a pilot
