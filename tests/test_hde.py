"""HDE encoder/decoder round-trip."""
from agent_core.server.hde import decode, encode


def _payload():
    return {
        "generated_at": "2026-12-23T14:00:00Z",
        "window": {"start": "2020-06-26", "end": "2020-07-24", "from": 120, "to": 140},
        "patterns": ["P10", "P13"],
        "definitions": {"triggered": "detector event, backward looking",
                         "lookahead": "hindsight research list"},
        "trades": [
            {"symbol": "ANANTRAJ", "pattern": "P10", "entry_price": 23.1,
             "status": "INVALIDATED", "pnl": -608, "exit_reason": None},
            {"symbol": "ZENTEC", "pattern": "P13", "entry_price": 52.05,
             "status": "INVALIDATED", "pnl": -723, "exit_reason": "gap_invalidation"},
        ],
        "steps": [
            {"session": 121, "date": "2020-06-29",
             "triggered": [{"symbol": "AAVAS", "target_pct": 18.6058, "quality_score": 63.6}],
             "lookahead": [{"symbol": "ITI", "gain_pct": 24.7, "entry": 107.7}]},
            {"session": 122, "date": "2020-06-30",
             "triggered": [], "lookahead": []},
        ],
    }


def test_hde_round_trip():
    payload = _payload()
    text = encode(payload)
    assert "@meta:" in text and "@schema:" in text
    assert "trades:" in text and "steps:" in text
    assert "ANANTRAJ,P10," in text          # plain text values stay bare (no triple quotes)
    assert decode(text) == payload


def test_hde_quotes_commas_and_unicode():
    payload = {"note": "a, b", "trades": [{"symbol": "X,Y", "reason": "split, bonus ✓"}]}
    assert decode(encode(payload)) == payload


def test_hde_strict_on_ragged_rows():
    try:
        encode({"trades": [{"a": 1}, {"b": 2}]})
    except ValueError as exc:
        assert "identical keys" in str(exc)
    else:
        raise AssertionError("ragged rows must raise")
