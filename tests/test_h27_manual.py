"""H27 task 1 guards: the manual drop refuses non-data and registers honestly.

Run: conda run -n myenv pytest tests/test_h27_manual.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import manual  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402

HEADER = "Country,Category,Flow name,Flow code,Flow unit,1970,1971\n"


def _drop(tmp_path: Path, rows: int = 1000) -> Path:
    path = tmp_path / "materials.csv"
    body = "".join(f"India,Biomass,Domestic Extraction,DE,t,{i},{i + 1}\n"
                   for i in range(rows))
    path.write_text(HEADER + body)
    return path


def test_refuses_an_html_page(tmp_path):
    path = tmp_path / "page.csv"
    path.write_text("<html><body>" + "forbidden " * 200 + "</body></html>")
    with pytest.raises(ValueError, match="HTML"):
        manual.validate(path, manual.DROPS["unep_mfa"])


def test_refuses_a_pdf(tmp_path):
    path = tmp_path / "report.pdf"
    path.write_bytes(b"%PDF-1.7\n" + b"0" * 2048)
    with pytest.raises(ValueError, match="PDF"):
        manual.validate(path, manual.DROPS["unep_mfa"])


def test_unrecognised_csv_is_unclassified_not_registered(tmp_path):
    path = tmp_path / "notes.csv"
    path.write_text("hello,world\n" + "x,y\n" * 600)
    rows = manual.scan(tmp_path)
    assert [r["status"] for r in rows] == ["unclassified"]
    assert rows[0]["source_id"] is None


def test_valid_drop_registers_as_manual_with_unconfirmed_licence(tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    path = _drop(inbox)
    rows = manual.scan(inbox)
    assert rows[0]["status"] == "valid" and rows[0]["source_id"] == "unep_mfa"

    store = VaultStore(tmp_path / "vault")
    entry = manual.register(store, rows[0], "2026-11-24")
    assert entry["manual"] is True
    assert entry["license"] is None
    assert entry["manual_meta"]["license_status"] == "unconfirmed"
    assert entry["manual_meta"]["validation"]["rows"] == 1000
    assert store.verify_source("unep_mfa")["ok"]


def test_sidecar_supplies_url_and_licence(tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    path = _drop(inbox)
    manual.sidecar_path(path).write_text(json.dumps({
        "source_id": "unep_mfa", "url": "https://example.org/mfa",
        "license": "CC BY 4.0", "retrieved": "2026-11-23"}))
    row = manual.scan(inbox)[0]
    entry = manual.register(VaultStore(tmp_path / "vault"), row, "2026-11-24")
    assert entry["url"] == "https://example.org/mfa"
    assert entry["license"] == "CC BY 4.0"
    assert entry["manual_meta"]["license_status"] == "supplied"
