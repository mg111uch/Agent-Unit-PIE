"""Reserved brain-mapping prior (H09).

This interface exists so later work can plug in a neural prior without changing
the agent schema. It is **not implemented**: calling `prior()` raises, and no
user, consent or neural data is read or stored here.
"""
from __future__ import annotations

from typing import Any, Dict, Optional


class BrainMapNotAvailable(NotImplementedError):
    """Raised on any attempt to use real brain-mapping."""


class BrainMapPrior:
    """Placeholder interface; deliberately refuses to produce values."""

    name = "brain_map_reserved"
    status = "planned_only"

    def __init__(self, *_: Any, source: Optional[str] = None, **__: Any) -> None:
        # Arguments are accepted so callers can be written now, but ignored.
        self.source = source

    def available(self) -> bool:
        return False

    def prior(self, agents: Any = None, **_: Any) -> None:
        """Return `None` when unused; raise as soon as real agents are passed."""
        if agents is None:
            return None
        raise BrainMapNotAvailable(
            "brain mapping is planned only; no neural or user data is used in H09")

    def describe(self) -> Dict[str, Any]:
        return {"name": self.name, "status": self.status, "available": False,
                "reason": "reserved interface; real brain-mapping is out of scope"}


def get_prior(*args: Any, **kwargs: Any) -> None:
    """Module-level guard so accidental use fails loudly."""
    raise BrainMapNotAvailable(
        "BrainMapPrior is a reserved interface; it returns no values")


__all__ = ["BrainMapPrior", "BrainMapNotAvailable", "get_prior"]
