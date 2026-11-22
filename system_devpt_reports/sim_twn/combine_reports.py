#!/usr/bin/env python3

from pathlib import Path
import re

OUTPUT = Path("combined_completion_reports.md")

# Match H13 through H20 filenames
files = sorted(
    file for file in Path(".").glob("H*.md")
    if re.match(r"^H(?:2[1-5])_", file.name)
)

# Match completion report headings with variable dates
marker_pattern = re.compile(
    r"^## Completion report(?:\s*\([^)]*\))?\s*$"
)

if not files:
    print("No matching input files found.")
    raise SystemExit(1)

with OUTPUT.open("w", encoding="utf-8") as out:
    for file in files:
        lines = file.read_text(encoding="utf-8").splitlines(keepends=True)

        marker_index = next(
            (
                i for i, line in enumerate(lines)
                if marker_pattern.match(line.rstrip("\r\n"))
            ),
            None
        )

        if marker_index is None:
            print(f"WARNING: Marker not found: {file.name}")
            continue

        out.write(f"\n---\n\n<!-- Source: {file.name} -->\n\n")
        out.writelines(lines[marker_index:])

        print(f"Extracted: {file.name}")

print(f"\nCompleted: {OUTPUT.resolve()}")
print(f"Output size: {OUTPUT.stat().st_size:,} bytes")
