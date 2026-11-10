"""Name and number normalisation shared by H05 fetchers."""
from __future__ import annotations

import re
from typing import Any, Optional

STATE_ALIASES = {
    "nct of delhi": "delhi",
    "delhi": "delhi",
    "orissa": "odisha",
    "pondicherry": "puducherry",
    "uttaranchal": "uttarakhand",
    "jammu & kashmir": "jammu & kashmir",
    "andaman & nicobar islands": "andaman & nicobar islands",
    "dadra & nagar haveli": "dadra & nagar haveli",
    "daman & diu": "daman & diu",
}


def slugify(name: str) -> str:
    """Stable city id: 'Greater Mumbai UA' -> 'greater_mumbai'."""
    text = str(name or "").strip().lower()
    text = re.sub(r"\s*\((?:ua|m corp\.?|municipal corporation)\)\s*$", "", text)
    text = re.sub(r"\s+ua\s*$", "", text)
    text = text.replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def clean_label(name: str) -> str:
    """Display name without census padding or the 'UA' suffix."""
    text = re.sub(r"\s+", " ", str(name or "")).strip()
    text = re.sub(r"\s*\((?:UA)\)\s*$", "", text, flags=re.I)
    return re.sub(r"\s+UA$", "", text, flags=re.I).strip()


def state_key(name: str) -> str:
    """Normalise a state/UT label so census and RBI rows can be joined."""
    text = re.sub(r"[@&$*#]", "&" if "&" in str(name) else " ", str(name or ""))
    text = re.sub(r"\s+", " ", text).strip().lower()
    text = re.sub(r"\s*&\s*", " & ", text)
    text = text.replace("nct of delhi", "delhi")
    return STATE_ALIASES.get(text, text)


def parse_number(value: Any) -> Optional[float]:
    """Indian-format number -> float; '-', '', None stay None (never zero)."""
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    text = str(value).strip().replace(",", "")
    if text in {"", "-", "--", "NA", "N/A"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


__all__ = ["slugify", "clean_label", "state_key", "parse_number"]
