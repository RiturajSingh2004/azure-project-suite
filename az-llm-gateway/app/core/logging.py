from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime

from app.config import Settings

_OTEL_INITIALIZED = False


class JsonLogFormatter(logging.Formatter):
    """Structured JSON log formatter compatible with Azure Container Apps & Log Analytics."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        event_data = getattr(record, "gateway_event", None)
        if event_data is not None:
            payload["gateway_event"] = event_data
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging_and_otel(settings: Settings) -> None:
    """Configure JSON stdout logging and optional Azure Monitor OpenTelemetry export."""
    global _OTEL_INITIALIZED

    root = logging.getLogger()
    root.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())
    root.handlers = [handler]

    # Silence chatty Azure SDK HTTP/QuickPulse loggers to protect our 0.1 GB/day Log Analytics cap
    for noisy_logger in (
        "azure.core.pipeline.policies.http_logging_policy",
        "azure.monitor.opentelemetry.exporter.export._base",
        "azure.identity",
        "httpx",
    ):
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    if settings.applicationinsights_connection_string and not _OTEL_INITIALIZED:
        try:
            from azure.monitor.opentelemetry import configure_azure_monitor

            configure_azure_monitor(
                connection_string=settings.applicationinsights_connection_string,
                logger_name="az_llm_gateway",
            )
            _OTEL_INITIALIZED = True
            logging.getLogger("az_llm_gateway").info(
                "Azure Monitor OpenTelemetry configured"
            )
        except Exception:
            logging.getLogger("az_llm_gateway").warning(
                "Failed to initialize Azure Monitor OpenTelemetry; continuing with stdout logs",
                exc_info=True,
            )
