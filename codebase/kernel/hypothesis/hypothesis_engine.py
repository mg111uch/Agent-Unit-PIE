from __future__ import annotations

from typing import Dict, List, Optional, Any
from collections import defaultdict
import time

from kernel.utils.logger import get_child_logger

from kernel.schemas.pattern_schema import PatternSchema
from kernel.schemas.signal_schema import SignalSchema
from kernel.schemas.event_schema import EventSchema
from kernel.schemas.hypothesis_schema import HypothesisSchema
from kernel.config.kernel_config import HYPOTHESIS_CONFIDENCE_BUMP, HYPOTHESIS_CONFIDENCE_PENALTY

from kernel.patterns.pattern_engine import pattern_engine

from kernel.memory.semantic_memory import (
    semantic_memory
)

logger = get_child_logger(
    "hypothesis_engine"
)

Hypothesis = HypothesisSchema

# HYPOTHESIS ENGINE

class HypothesisEngine:
    def __init__(self):
        self.hypotheses: Dict[
            str,
            Hypothesis
        ] = {}
        self.type_index = defaultdict(list)
        self.category_index = defaultdict(list)
        self.status_index = defaultdict(list)

    # CREATE HYPOTHESIS
    def create_hypothesis(
        self,
        hypothesis_id: str,
        title: str,
        description: str,
        hypothesis_type: str,
        category: str = "general",
        confidence: float = 0.5,
        plausibility: float = 0.5,
        novelty: float = 0.5,
        related_patterns: Optional[
            List[str]
        ] = None,
        related_concepts: Optional[
            List[str]
        ] = None,
        predictions: Optional[
            List[str]
        ] = None,
        metadata: Optional[Dict] = None,
        force: bool = False,
    ) -> Hypothesis | Dict[str, Any]:
        if not force:
            from kernel.hypothesis.contradiction_gate import check_hypothesis_contradiction
            blocked, conflicts = check_hypothesis_contradiction(
                title, description, category, predictions or [],
                hypotheses=self.hypotheses)
            if blocked:
                return {"blocked": True,
                        "reason": "Contradicts existing hypothesis. Resolve prior claim or re-run with force=True after user approval.",
                        "conflicts": conflicts}
        hypothesis = Hypothesis(
            hypothesis_id=hypothesis_id,
            title=title,
            description=description,
            hypothesis_type=hypothesis_type,
            category=category,
            confidence=confidence,
            plausibility=plausibility,
            novelty=novelty,
            related_patterns=
            related_patterns or [],
            related_concepts=
            related_concepts or [],
            predictions=
            predictions or [],
            metadata=
            metadata or {},
        )
        self.register_hypothesis(
            hypothesis
        )
        return hypothesis
    # REGISTER
    def register_hypothesis(
        self,
        hypothesis: Hypothesis
    ):
        self.hypotheses[
            hypothesis.hypothesis_id
        ] = hypothesis
        self.type_index[
            hypothesis.hypothesis_type
        ].append(
            hypothesis.hypothesis_id
        )
        self.category_index[
            hypothesis.category
        ].append(
            hypothesis.hypothesis_id
        )
        self.status_index[
            hypothesis.status
        ].append(
            hypothesis.hypothesis_id
        )
        logger.debug(
            f"Hypothesis registered: "
            f"{hypothesis.hypothesis_id}"
        )
        # persist to single SQLite + semantic memory (like topic_store)
        try:
            from kernel.persistence.db import kernel_db
            kernel_db.save_hypothesis(
                hypothesis_id=hypothesis.hypothesis_id,
                title=hypothesis.title,
                description=hypothesis.description,
                hypothesis_type=hypothesis.hypothesis_type,
                category=hypothesis.category,
                confidence=hypothesis.confidence,
                status=hypothesis.status,
                supporting=list(hypothesis.supporting_evidence),
                contradicting=list(hypothesis.contradicting_evidence),
                created_at=hypothesis.created_at,
                updated_at=hypothesis.updated_at,
            )
        except Exception as e:
            # SF-09: a failed persist used to leave the hypothesis RAM-only.
            from kernel.utils.fallbacks import bump
            bump("hypothesis.persist", f"{hypothesis.hypothesis_id}: {type(e).__name__}: {e}")
        try:
            self.export_to_semantic_memory(hypothesis.hypothesis_id)
        except Exception as e:
            from kernel.utils.fallbacks import bump
            bump("hypothesis.export", f"{hypothesis.hypothesis_id}: {type(e).__name__}: {e}")

    def hydrate(self, force: bool = False):
        """Load persisted hypotheses from DB (cross-process resume)."""
        if self.hypotheses and not force:
            return
        try:
            from kernel.persistence.db import kernel_db
            for row in kernel_db.load_all_hypotheses():
                hid = row["hypothesis_id"]
                if hid in self.hypotheses and not force:
                    continue
                # reconstruct HypothesisSchema
                h = Hypothesis(
                    hypothesis_id=row["hypothesis_id"],
                    title=row["title"],
                    description=row["description"],
                    hypothesis_type=row["hypothesis_type"],
                    category=row["category"],
                    confidence=row["confidence"],
                    status=row["status"],
                    supporting_evidence=row.get("supporting_evidence") or [],
                    contradicting_evidence=row.get("contradicting_evidence") or [],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
                # preserve predictions/metadata if present via full row (fallback)
                self.hypotheses[hid] = h
                self.type_index[h.hypothesis_type].append(hid)
                self.category_index[h.category].append(hid)
                self.status_index[h.status].append(hid)
        except Exception as e:
            # SF-09: hydrate failure would silently drop persisted hypotheses.
            from kernel.utils.fallbacks import bump
            bump("hypothesis.hydrate", f"{type(e).__name__}: {e}")
    # AUTO GENERATE FROM PATTERNS
    def generate_from_patterns(
        self,
        patterns: List[PatternSchema]
    ) -> List[Hypothesis]:
        hypotheses = []
        for pattern in patterns:
            title = (
                f"Hypothesis from "
                f"{pattern.pattern_type}"
            )
            description = (
                f"Observed pattern "
                f"'{pattern.title}' "
                f"may indicate deeper "
                f"causal structure."
            )
            hypothesis_id = (
                f"hypothesis_"
                f"{pattern.pattern_id}"
            )
            hypothesis = self.create_hypothesis(
                hypothesis_id=
                hypothesis_id,
                title=title,
                description=description,
                hypothesis_type=
                "pattern_inference",
                category=
                pattern.category,
                confidence=
                pattern.metrics.confidence,
                plausibility=
                pattern.metrics.confidence,
                novelty=0.6,
                related_patterns=[
                    pattern.pattern_id
                ],
                related_concepts=
                pattern.metadata.tags,
                predictions=[
                    "Pattern likely to "
                    "repeat in future.",
                    "Related signals may "
                    "show similar behaviour.",
                ],
                metadata={
                    "source_pattern":
                    pattern.pattern_id,
                },
            )
            hypotheses.append(
                hypothesis
            )
        return hypotheses
    # ADD EVIDENCE
    def add_supporting_evidence(
        self,
        hypothesis_id: str,
        evidence_id: str,
    ):
        hypothesis = self.hypotheses.get(
            hypothesis_id
        )
        if not hypothesis:
            return
        if (
            evidence_id
            not in
            hypothesis.supporting_evidence
        ):
            hypothesis.supporting_evidence.append(
                evidence_id
            )
            hypothesis.confidence = min(
                1.0,
                hypothesis.confidence + HYPOTHESIS_CONFIDENCE_BUMP
            )
            hypothesis.updated_at = (
                time.time()
            )
    def add_contradicting_evidence(
        self,
        hypothesis_id: str,
        evidence_id: str,
    ):
        hypothesis = self.hypotheses.get(
            hypothesis_id
        )
        if not hypothesis:
            return
        if (
            evidence_id
            not in
            hypothesis.contradicting_evidence
        ):
            hypothesis.contradicting_evidence.append(
                evidence_id
            )
            hypothesis.confidence = max(
                0.0,
                hypothesis.confidence - HYPOTHESIS_CONFIDENCE_PENALTY
            )
            hypothesis.updated_at = (
                time.time()
            )
    # VALIDATION
    def validate_hypothesis(
        self,
        hypothesis_id: str
    ) -> Dict[str, Any]:
        hypothesis = self.hypotheses.get(
            hypothesis_id
        )
        if not hypothesis:
            return {
                "valid": False
            }
        support_count = len(
            hypothesis.supporting_evidence
        )
        contradiction_count = len(
            hypothesis.contradicting_evidence
        )
        total = (
            support_count
            + contradiction_count
        )
        validation_score = 0.5
        if total > 0:
            validation_score = (
                support_count / total
            )
        if validation_score >= 0.7:
            status = "supported"
        elif validation_score <= 0.3:
            status = "rejected"
        else:
            status = "uncertain"
        hypothesis.status = status
        hypothesis.updated_at = time.time()
        return {
            "hypothesis_id":
            hypothesis_id,
            "validation_score":
            validation_score,
            "support_count":
            support_count,
            "contradiction_count":
            contradiction_count,
            "status":
            status,
        }
    # SEARCH
    def get_hypothesis(
        self,
        hypothesis_id: str
    ) -> Optional[Hypothesis]:
        return self.hypotheses.get(
            hypothesis_id
        )
    def get_by_type(
        self,
        hypothesis_type: str
    ) -> List[Hypothesis]:
        ids = self.type_index.get(
            hypothesis_type,
            []
        )
        return [
            self.hypotheses[hid]
            for hid in ids
            if hid in self.hypotheses
        ]
    def get_by_category(
        self,
        category: str
    ) -> List[Hypothesis]:
        ids = self.category_index.get(
            category,
            []
        )
        return [
            self.hypotheses[hid]
            for hid in ids
            if hid in self.hypotheses
        ]
    def get_by_status(
        self,
        status: str
    ) -> List[Hypothesis]:
        ids = self.status_index.get(
            status,
            []
        )
        return [
            self.hypotheses[hid]
            for hid in ids
            if hid in self.hypotheses
        ]
    # SEMANTIC EXPORT
    def export_to_semantic_memory(
        self,
        hypothesis_id: str
    ):
        hypothesis = self.hypotheses.get(
            hypothesis_id
        )
        if not hypothesis:
            return
        semantic_memory.create_node(
            node_id=
            hypothesis.hypothesis_id,
            node_type=
            hypothesis.hypothesis_type,
            title=
            hypothesis.title,
            content=
            hypothesis.description,
            concepts=
            hypothesis.related_concepts,
            tags=[
                hypothesis.hypothesis_type,
                hypothesis.category,
                hypothesis.status,
            ],
            importance=
            hypothesis.confidence,
            confidence=
            hypothesis.plausibility,
            metadata={
                "status":
                hypothesis.status,
                "hypothesis_id":
                hypothesis.hypothesis_id,
                "predictions":
                hypothesis.predictions,
                "related_patterns":
                hypothesis.related_patterns,
            },
        )
    # STATS
    def stats(self) -> Dict[str, Any]:
        return {
            "total_hypotheses":
            len(self.hypotheses),
            "types":
            len(self.type_index),
            "categories":
            len(self.category_index),
            "statuses":
            len(self.status_index),
        }

    # CLEAR
    def clear(self):
        self.hypotheses.clear()
        self.type_index.clear()
        self.category_index.clear()
        self.status_index.clear()
        logger.warning(
            "Hypothesis engine cleared"
        )
        try:
            from kernel.persistence.db import kernel_db
            # not deleting DB rows here — use kernel_db.conn for explicit wipe if needed
        except Exception:
            pass

# GLOBAL ENGINE

hypothesis_engine = (
    HypothesisEngine()
)