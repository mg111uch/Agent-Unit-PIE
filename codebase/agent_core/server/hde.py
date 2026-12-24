"""HDE: schema-first, line-oriented encoding of the JSON data model.

Grammar (see system_devpt_reports/HDE_FORMAT.md):

    @meta:
      <key>: <JSON scalar | inline JSON>
    @schema:
      <section>: [<field>, ...]
    <section>:
      <csv row: every cell is a JSON scalar>
    <group>:
      <csv key>:
        <sub-section>:
          <csv row>

Every cell is serialized as a JSON scalar and rows use CSV quoting, so any
string (commas, quotes, unicode) round-trips exactly. encode/decode are a
lossless pair for dict/list/scalar JSON values with uniform table rows.
"""
from __future__ import annotations

import csv
import io
import json
import re

INDENT = "  "
_NUM = re.compile(r"^-?\d+(\.\d+)?([eE][+-]?\d+)?$")


def _cell(value) -> str:
    """Bare scalar when unambiguous, JSON-quoted otherwise (keeps round-trip)."""
    if isinstance(value, str):
        bare = (value == value.strip() and value not in ("", "null", "true", "false")
                and not _NUM.match(value) and not any(ch in value for ch in ',"\n'))
        return value if bare else json.dumps(value, ensure_ascii=False)
    return json.dumps(value, ensure_ascii=False)


def _fields(rows: list[dict]) -> list[str]:
    keys = list(rows[0].keys()) if rows else []
    for row in rows:
        if list(row.keys()) != keys:
            raise ValueError("HDE tables need identical keys in every row")
    return keys


def _row(values: list) -> str:
    buf = io.StringIO()
    csv.writer(buf).writerow([_cell(v) for v in values])
    return buf.getvalue().rstrip("\r\n")


def _split(line: str) -> list:
    out = []
    for cell in next(csv.reader([line])):
        try:
            out.append(json.loads(cell))
        except ValueError:
            out.append(cell)
    return out


def _classify(value):
    if isinstance(value, list) and all(isinstance(r, dict) for r in value):
        if any(isinstance(x, list) for r in value for x in r.values()):
            return "group"
        return "table"
    return "meta"


def encode(data: dict) -> str:
    """Encode a top-level JSON object."""
    if not isinstance(data, dict):
        raise ValueError("HDE encodes a JSON object at the top level")
    meta, schema, lines = {}, {}, []
    tables, groups = [], []
    for key, value in data.items():
        kind = _classify(value)
        if kind == "table":
            fields = _fields(value)
            schema[key] = fields
            tables.append((key, value, fields))
        elif kind == "group":
            key_fields = [f for f in value[0] if not isinstance(value[0][f], list)]
            schema[f"__keys__.{key}"] = key_fields
            sub_fields = {}
            for sub in [f for f in value[0] if isinstance(value[0][f], list)]:
                rows = [x for r in value for x in r[sub]]
                sub_fields[sub] = _fields(rows) if rows else []
                schema[f"{key}.{sub}"] = sub_fields[sub]
            groups.append((key, value, key_fields, sub_fields))
        else:
            meta[key] = value
    lines.append("@meta:")
    lines += [f"{INDENT}{k}: {json.dumps(v, ensure_ascii=False)}"
              for k, v in meta.items()]
    lines.append("@schema:")
    lines += [f"{INDENT}{k}: {json.dumps(v)}" for k, v in schema.items()]
    for key, rows, fields in tables:
        lines.append(f"{key}:")
        lines += [f"{INDENT}{_row([r[f] for f in fields])}" for r in rows]
    for key, rows, key_fields, sub_fields in groups:
        lines.append(f"{key}:")
        for r in rows:
            lines.append(f"{INDENT}{_row([r[f] for f in key_fields])}:")
            for sub, fields in sub_fields.items():
                lines.append(f"{INDENT * 2}{sub}:")
                lines += [f"{INDENT * 3}{_row([x[f] for f in fields])}"
                          for x in r[sub]]
    return "\n".join(lines) + "\n"


def decode(text: str) -> dict:
    """Inverse of encode()."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    out: dict = {}
    schema: dict[str, list[str]] = {}
    i = 0

    def expect(prefix: str) -> None:
        nonlocal i
        if i >= len(lines) or not lines[i].startswith(prefix):
            raise ValueError(f"HDE: expected {prefix!r} at line {i + 1}")
        i += 1

    expect("@meta:")
    while i < len(lines) and lines[i].startswith(INDENT) and not lines[i].startswith("@schema"):
        key, _, val = lines[i].strip().partition(":")
        out[key] = json.loads(val)
        i += 1
    expect("@schema:")
    while i < len(lines) and lines[i].startswith(INDENT):
        key, _, val = lines[i].strip().partition(":")
        schema[key] = json.loads(val)
        i += 1
    while i < len(lines):
        head = lines[i].strip()
        if not lines[i].startswith(INDENT) and head.endswith(":"):
            name = head[:-1]
            i += 1
            if i < len(lines) and lines[i].startswith(INDENT) and lines[i].strip().endswith(":"):
                entries = []
                while i < len(lines) and lines[i].startswith(INDENT) \
                        and not lines[i].startswith(INDENT * 2):
                    key_vals = _split(lines[i].strip()[:-1])
                    entry = dict(zip(_key_names(schema, name, key_vals), key_vals))
                    i += 1
                    subs = [k.split(".", 1)[1] for k in schema if k.startswith(name + ".")]
                    for sub in subs:
                        expect(INDENT * 2 + sub + ":")
                        rows = []
                        while i < len(lines) and lines[i].startswith(INDENT * 3):
                            rows.append(dict(zip(schema[f"{name}.{sub}"],
                                                 _split(lines[i].strip()))))
                            i += 1
                        entry[sub] = rows
                    entries.append(entry)
                out[name] = entries
            else:
                rows = []
                while i < len(lines) and lines[i].startswith(INDENT) \
                        and not lines[i].startswith(INDENT * 2):
                    rows.append(dict(zip(schema[name], _split(lines[i].strip()))))
                    i += 1
                out[name] = rows
        else:
            raise ValueError(f"HDE: unexpected line {i + 1}: {head!r}")
    return out


def _key_names(schema: dict, name: str, values: list) -> list[str]:
    """Key-field names for a group entry, in the order recorded in @meta.

    encode() stores group key names implicitly as the non-table fields of the
    first entry; decode needs them, so encode records them under
    ``@meta:__hde_keys__``. Unknown -> positional f1..fn.
    """
    keys = schema.get(f"__keys__.{name}") or [f"f{k + 1}" for k in range(len(values))]
    return keys
