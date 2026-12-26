from __future__ import annotations

import logging
import threading
from pathlib import Path

from app.schemas import GatewayEvent

logger = logging.getLogger("az_llm_gateway.events")


class EventEmitter:
    """Emits GatewayEvent v1 records to structured stdout logs and optional local JSONL."""

    def __init__(self, jsonl_path: str | None = None) -> None:
        self._jsonl_path = Path(jsonl_path) if jsonl_path else None
        self._lock = threading.Lock()
        if self._jsonl_path is not None:
            self._jsonl_path.parent.mkdir(parents=True, exist_ok=True)

    def emit(self, event: GatewayEvent) -> None:
        serialized = event.model_dump(mode="json")
        logger.info("gateway_event", extra={"gateway_event": serialized})

        if self._jsonl_path is not None:
            line = event.model_dump_json() + "\n"
            with self._lock, self._jsonl_path.open("a", encoding="utf-8") as fh:
                fh.write(line)
