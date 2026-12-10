from __future__ import annotations

from typing import Dict, List, Optional, Callable, Any
from collections import defaultdict
import traceback

from kernel.utils.logger import get_child_logger

from kernel.memory.memory_engine import memory_engine
from kernel.memory.working_memory import working_memory
from kernel.memory.episodic_memory import episodic_memory

from kernel.schemas.event_schema import EventSchema
from kernel.schemas.signal_schema import SignalSchema

from kernel.utils.ids import generate_id

logger = get_child_logger("event_engine")


def _event_from_dict(data: dict):
    """Rebuild an EventSchema (nested dataclasses) from `EventSchema.to_dict()`."""
    from kernel.schemas.event_schema import (
        EventEvidence, EventLocation, EventMetadata, EventMetrics,
        EventParticipant, EventRelation, EventSchema, EventSource,
    )

    def one(key, cls):
        value = data.get(key)
        return cls(**value) if isinstance(value, dict) else value

    def many(key, cls):
        return [cls(**x) if isinstance(x, dict) else x
                for x in (data.get(key) or [])]

    row = dict(data)
    for key, cls in (("source", EventSource), ("location", EventLocation),
                     ("metrics", EventMetrics), ("metadata", EventMetadata)):
        row[key] = one(key, cls)
    for key, cls in (("participants", EventParticipant),
                     ("evidence", EventEvidence), ("relations", EventRelation)):
        row[key] = many(key, cls)
    return EventSchema(**row)


# EVENT HANDLER

EventHandler = Callable[[EventSchema], Optional[Any]]

# EVENT ENGINE

class EventEngine:
    def __init__(self):
        # event_type -> handlers
        self.event_handlers: Dict[
            str,
            List[EventHandler]
        ] = defaultdict(list)
        self.event_history: List[str] = []
        self.recent_events: List[
            EventSchema
        ] = []
        self.max_recent_events = 1000
        self._events_hydrated = False

    # HYDRATION (persisted events survive a restart)
    def hydrate_events(self) -> int:
        """Load persisted events from kernel.db into recent_events (idempotent)."""
        if self._events_hydrated:
            return 0
        try:
            import json
            import sqlite3
            from kernel.persistence.db import DB_PATH
            known = {e.event_id for e in self.recent_events}
            loaded = 0
            # Fresh per-thread connection: the shared RO connection is not
            # safe when a TestClient/server thread used it first.
            with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
                rows = conn.execute(
                    "SELECT data_json FROM generic_memory WHERE memory_type='episodic'"
                ).fetchall()
            for (raw,) in rows:
                data = json.loads(raw) if isinstance(raw, str) else raw
                if not isinstance(data, dict) or not {"event_id", "event_type"} <= set(data):
                    continue  # Episodes/signals share this memory type
                if data["event_id"] in known:
                    continue
                self.recent_events.append(_event_from_dict(data))
                self.event_history.append(data["event_id"])
                known.add(data["event_id"])
                loaded += 1
                if len(self.recent_events) >= self.max_recent_events:
                    break
        except Exception as e:
            logger.warning(f"event hydration failed: {e}")
            return 0
        self._events_hydrated = True
        return loaded

    # EVENT EMISSION
    def emit_event(
        self,
        event: EventSchema,
        persist: bool = True,
        trigger_handlers: bool = True,
        add_to_working_memory: bool = True,
        create_episode: bool = True,
    ) -> EventSchema:
        # PERSIST
        if persist:
            memory_engine.save_event(
                event=event,
                memory_type="episodic"
            )
        # WORKING MEMORY
        if add_to_working_memory:
            # Get source_id from event.source if available
            source_id = getattr(event.source, 'source_id', 'unknown') if hasattr(event, 'source') else 'unknown'
            working_memory.add_memory(
                memory_id=event.event_id,
                memory_type="event",
                content=event.to_dict(),
                importance=event.metrics.importance,
                confidence=event.metrics.confidence,
                tags=[
                    event.event_type,
                    event.category
                ],
                metadata={
                    "source_id": source_id
                },
                ttl_seconds=7200,
            )
        # CREATE EPISODE
        if create_episode:
            episodic_memory.create_episode(
                episode_id=generate_id(
                    prefix="episode"
                ),
                episode_type=event.event_type,
                summary=event.description,
                entities=[
                    getattr(event.source, 'source_id', 'unknown') if hasattr(event, 'source') else 'unknown'
                ],
                events=[
                    event.event_id
                ],
                signals=list(getattr(event, 'evidence', [])),
                patterns=[],
                tags=event.metadata.tags,
                importance=event.metrics.importance,
                confidence=event.metrics.confidence,
                metadata={
                    "event_category":
                    event.category
                },
            )
        # HISTORY
        self.event_history.append(
            event.event_id
        )
        self.recent_events.append(
            event
        )
        if (
            len(self.recent_events)
            > self.max_recent_events
        ):
            self.recent_events.pop(0)
        logger.info(
            f"Event emitted: "
            f"{event.event_id}"
        )
        # HANDLERS
        if trigger_handlers:
            self._trigger_handlers(event)
        return event
    # CREATE EVENT
    def create_event(
        self,
        event_type: str,
        title: str,
        description: str,
        source_unit_id: Optional[str] = None,
        category: str = "general",
        subtype: str = "generic",
        confidence: float = 1.0,
        importance: float = 0.5,
        urgency: float = 0.5,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict] = None,
        signal_references: Optional[List[str]] = None,
        persist: bool = True,
        trigger_handlers: bool = True,
        create_episode: bool = True,
    ) -> EventSchema:
        event = EventSchema.create(
            event_type=event_type,
            title=title,
            description=description,
            category=category,
            subtype=subtype,
            source_type="agent",
            source_id=source_unit_id or "agent",
            source_name=title,
        )
        event.metrics.confidence = confidence
        event.metrics.importance = importance
        # Handle tags safely (EventMetadata uses 'labels' not 'tags')
        if tags:
            try:
                event.metadata.labels.update({f"tag_{i}": t for i, t in enumerate(tags)})
            except Exception:
                pass
        event.metadata.extra.update(
            metadata or {}
        )
        if signal_references:
            for signal_id in signal_references:
                event.add_signal_reference(
                    signal_id
                )
        return self.emit_event(
            event=event,
            persist=persist,
            trigger_handlers=trigger_handlers,
            create_episode=create_episode,
        )
    # SIGNAL -> EVENT
    def create_event_from_signal(
        self,
        signal: SignalSchema,
        event_type: str,
        title: str,
        description: str,
        importance_multiplier: float = 1.0,
    ) -> EventSchema:
        event = EventSchema.create(
            event_type=event_type,
            title=title,
            description=description,
            category=signal.category,
            subtype=signal.subtype,
            source_type="signal",
            source_id=getattr(signal, 'signal_id', 'unknown'),
        )
        event.metrics.confidence = (
            signal.metrics.confidence
        )
        event.metrics.importance = (
            signal.metrics.importance
            * importance_multiplier
        )
        event.metrics.urgency = (
            signal.metrics.urgency
        )
        event.add_signal_reference(
            signal.signal_id
        )
        event.metadata.tags.extend(
            signal.metadata.tags
        )
        return self.emit_event(
            event=event
        )
    # EVENT HANDLERS
    def register_handler(
        self,
        event_type: str,
        handler: EventHandler
    ):
        self.event_handlers[
            event_type
        ].append(handler)
        logger.info(
            f"Registered event handler: "
            f"{event_type}"
        )
    def unregister_handler(
        self,
        event_type: str,
        handler: EventHandler
    ):
        if (
            event_type
            not in self.event_handlers
        ):
            return
        if (
            handler
            in self.event_handlers[
                event_type
            ]
        ):
            self.event_handlers[
                event_type
            ].remove(handler)
            logger.info(
                f"Unregistered handler: "
                f"{event_type}"
            )
    # HANDLER EXECUTION
    def _trigger_handlers(
        self,
        event: EventSchema
    ):
        handlers = self.event_handlers.get(
            event.event_type,
            []
        )
        for handler in handlers:
            try:
                handler(event)
            except Exception as e:
                logger.error(
                    f"Event handler failed: "
                    f"{str(e)}"
                )
                traceback.print_exc()
    # QUERY (serves TimelineRetriever.retrieve_events)
    def query_events(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        event_types: Optional[List[str]] = None,
        unit_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        if not self._events_hydrated:
            self.hydrate_events()
        events = self.recent_events
        if event_types:
            events = [
                e for e in events
                if e.event_type in event_types
            ]
        if unit_id:
            events = [
                e for e in events
                if getattr(e.source, 'source_id', None) == unit_id
            ]
        if start_time:
            events = [
                e for e in events
                if (e.timestamp or '') >= start_time
            ]
        if end_time:
            events = [
                e for e in events
                if (e.timestamp or '') <= end_time
            ]
        return [e.to_dict() for e in events[-limit:]]
    # SEARCH
    def get_recent_events(
        self,
        limit: int = 10,
        event_type: Optional[str] = None
    ) -> List[EventSchema]:
        if not self._events_hydrated:
            self.hydrate_events()
        events = self.recent_events
        if event_type:
            events = [
                e for e in events
                if e.event_type == event_type
            ]
        return events[-limit:]
    def search_events_by_source(
        self,
        source_unit_id: str
    ) -> List[EventSchema]:
        return [
            event
            for event in self.recent_events
            if (
                getattr(event.source, 'source_id', None) == source_unit_id
            )
        ]
    def search_events_by_tag(
        self,
        tag: str
    ) -> List[EventSchema]:
        results = []
        for event in self.recent_events:
            if (
                tag
                in event.metadata.tags
            ):
                results.append(event)
        return results
    # EVENT CHAINS
    def link_events(
        self,
        parent_event: EventSchema,
        child_event: EventSchema
    ):
        parent_event.add_related_event(
            child_event.event_id
        )
        logger.info(
            f"Linked events: "
            f"{parent_event.event_id} -> "
            f"{child_event.event_id}"
        )
    # STATS
    def stats(self) -> Dict[str, Any]:
        return {
            "total_event_history":
            len(self.event_history),
            "recent_events":
            len(self.recent_events),
            "registered_event_types":
            len(self.event_handlers),
            "total_handlers":
            sum(
                len(v)
                for v in self.event_handlers.values()
            ),
        }

    # CLEAR
    def clear_recent_events(self):
        self.recent_events.clear()
        self._events_hydrated = True  # explicit clear must not immediately refill
        logger.warning(
            "Recent events cleared"
        )

# GLOBAL ENGINE

event_engine = EventEngine()