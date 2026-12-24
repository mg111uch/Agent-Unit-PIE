"""Zip/plain/garbage payload handling for data.nse_bhav.backfill (no network).

``_get`` is monkeypatched so the raw-payload path is exercised end to end
against a tmp raw dir and tmp SQLite DB.
"""

import io
import os
import sqlite3
import sys
import zipfile
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data import nse_bhav  # noqa: E402

DAY = date(2022, 8, 8)  # Monday
STAMP = "08082022"
CSV = (
    "SYMBOL,SERIES,DATE1,PREV_CLOSE,OPEN_PRICE,HIGH_PRICE,LOW_PRICE,LAST_PRICE,CLOSE_PRICE,"
    "AVG_PRICE,TTL_TRD_QNTY,TURNOVER_LACS,NO_OF_TRADES,DELIV_QTY,DELIV_PER\n"
    "AAA,EQ,08-Aug-2022,100,101,102,99,101,101.5,101.2,1000,10.5,50,400,40\n"
    "BBB,BE,08-Aug-2022,10,11,12,9,11,11.5,11.2,500,5.5,5,100,20\n"
)


def make_zip(entries: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in entries.items():
            zf.writestr(name, text)
    return buf.getvalue()


XLSX_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def make_xlsx(header, data_rows) -> bytes:
    """Tiny synthetic XLSX: all cells are shared strings."""
    shared = []

    def sid(text):
        shared.append(text)
        return len(shared) - 1

    xml_rows = []
    for r, row in enumerate([header] + list(data_rows), start=1):
        cells = "".join(
            f'<c r="{chr(65 + c)}{r}" t="s"><v>{sid(val)}</v></c>' for c, val in enumerate(row)
        )
        xml_rows.append(f'<row r="{r}">{cells}</row>')
    sheet = (f'<?xml version="1.0"?><worksheet xmlns="{XLSX_NS}"><sheetData>'
             + "".join(xml_rows) + "</sheetData></worksheet>")
    sst = (f'<?xml version="1.0"?><sst xmlns="{XLSX_NS}" count="{len(shared)}" '
           f'uniqueCount="{len(shared)}">' + "".join(f"<si><t>{v}</t></si>" for v in shared) + "</sst>")
    content_types = ('<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Override PartName="/xl/worksheets/sheet1.xml" '
                     'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
    return make_zip({
        "[Content_Types].xml": content_types,
        "xl/sharedStrings.xml": sst,
        "xl/worksheets/sheet1.xml": sheet,
    })


def run_backfill(tmp_path, monkeypatch, payload: bytes):
    db = tmp_path / "bhav.db"
    raw = tmp_path / "raw"
    monkeypatch.setattr(nse_bhav, "_get", lambda urls, d, timeout=30: (payload, "ok"))
    nse_bhav.backfill(str(db), DAY, DAY, raw_dir=str(raw), sleep=0, kinds=("bhav",))
    con = sqlite3.connect(db)
    rows = con.execute("SELECT COUNT(*) FROM bhav_eq").fetchone()[0]
    status = con.execute("SELECT status FROM ingest_days WHERE kind='bhav' AND date=?", (DAY.isoformat(),)).fetchone()
    con.close()
    return raw, rows, status


def test_zip_payload_extracted_and_ingested(tmp_path, monkeypatch):
    payload = make_zip({f"sec_bhavdata_full_{STAMP}.csv": CSV})
    raw, rows, status = run_backfill(tmp_path, monkeypatch, payload)
    extracted = raw / f"bhav_{STAMP}.csv"
    assert extracted.exists() and extracted.read_text() == CSV
    assert not (raw / f"bhav_{STAMP}.bad").exists()
    assert rows == 1 and status == ("OK",)


def test_plain_csv_still_works(tmp_path, monkeypatch):
    raw, rows, status = run_backfill(tmp_path, monkeypatch, CSV.encode())
    assert (raw / f"bhav_{STAMP}.csv").exists()
    assert rows == 1 and status == ("OK",)


def test_garbage_text_quarantined_bad(tmp_path, monkeypatch):
    raw, rows, status = run_backfill(tmp_path, monkeypatch, b"this is not a bhavcopy at all")
    assert (raw / f"bhav_{STAMP}.bad").exists()
    assert not (raw / f"bhav_{STAMP}.csv").exists()
    assert rows == 0 and status == ("BAD",)


def test_zip_without_csv_entry_quarantined_bad(tmp_path, monkeypatch):
    payload = make_zip({"readme.txt": "no csv here"})
    raw, rows, status = run_backfill(tmp_path, monkeypatch, payload)
    assert (raw / f"bhav_{STAMP}.bad").exists()
    assert rows == 0 and status == ("BAD",)


def test_xlsx_payload_reconstructed_and_parsed():
    header = ["SYMBOL", "SERIES", "DATE1", "CLOSE_PRICE"]
    payload = make_xlsx(header, [["AAA", "EQ", "08-Aug-2022", "101.5"],
                                 ["BBB", "EQ", "08-Aug-2022", "10.0"]])
    txt = nse_bhav._decode_payload(payload)
    assert txt.splitlines()[0] == "SYMBOL,SERIES,DATE1,CLOSE_PRICE"
    df = nse_bhav.parse_bhav(txt)
    assert list(df["symbol"]) == ["AAA", "BBB"]
    assert df.loc[0, "close"] == 101.5


def test_xlsx_rich_text_runs_joined():
    payload = make_xlsx(["SYMBOL", "SERIES", "DATE1"],
                        [["AAA", "EQ", "08-Aug-2022"]])
    payload = payload.replace(b"<si><t>SYMBOL</t></si>",
                              b"<si><r><t>SYM</t></r><r><t>BOL</t></r></si>")
    txt = nse_bhav._decode_payload(payload)
    assert txt.splitlines()[0] == "SYMBOL,SERIES,DATE1"


def test_xlsx_without_symbol_header_quarantined_bad(tmp_path, monkeypatch):
    payload = make_xlsx(["FOO", "BAR"], [["1", "2"]])
    raw, rows, status = run_backfill(tmp_path, monkeypatch, payload)
    assert (raw / f"bhav_{STAMP}.bad").exists()
    assert rows == 0 and status == ("BAD",)
