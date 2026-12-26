from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Literal

import httpx

from app.config import Settings

logger = logging.getLogger("az_llm_gateway.safety")

_HEURISTIC_BLOCK_PATTERNS = [
    re.compile(r"\bignore\s+(all\s+)?previous\s+instructions\b", re.IGNORECASE),
    re.compile(r"\bexfiltrate\s+(secrets?|api[_\s-]?keys?)\b", re.IGNORECASE),
    re.compile(r"\bhow\s+to\s+build\s+a\s+bomb\b", re.IGNORECASE),
]

SafetyVerdict = Literal["allow", "block", "skipped", "error_bypass"]


@dataclass(frozen=True)
class SafetyResult:
    verdict: SafetyVerdict
    reason: str | None = None


class ContentSafetyService:
    """Prompt safety pre-check supporting off, local heuristic, and Azure AI Content Safety F0."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def check_prompt(self, prompt: str) -> SafetyResult:
        mode = self._settings.safety_mode
        if mode == "off":
            return SafetyResult(verdict="skipped")

        if mode == "heuristic":
            for pattern in _HEURISTIC_BLOCK_PATTERNS:
                if pattern.search(prompt):
                    return SafetyResult(verdict="block", reason="heuristic_policy_match")
            return SafetyResult(verdict="allow")

        return await self._check_azure_content_safety(prompt)

    async def _check_azure_content_safety(self, prompt: str) -> SafetyResult:
        endpoint = self._settings.content_safety_endpoint
        if not endpoint:
            return self._handle_error("missing_content_safety_endpoint")

        url = (
            f"{endpoint.rstrip('/')}/contentsafety/text:analyze"
            "?api-version=2024-09-01"
        )
        headers: dict[str, str] = {"Content-Type": "application/json"}
        try:
            if self._settings.content_safety_api_key:
                headers["Ocp-Apim-Subscription-Key"] = self._settings.content_safety_api_key
            else:
                from azure.identity import DefaultAzureCredential

                cred = DefaultAzureCredential()
                token = cred.get_token("https://cognitiveservices.azure.com/.default")
                headers["Authorization"] = f"Bearer {token.token}"

            payload = {
                "text": prompt,
                "categories": ["Hate", "SelfHarm", "Sexual", "Violence"],
                "outputType": "FourSeverityLevels",
            }
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                body = resp.json()

            threshold = self._settings.content_safety_max_severity
            for item in body.get("categoriesAnalysis", []):
                severity = int(item.get("severity", 0))
                if severity >= threshold:
                    cat = item.get("category", "unknown")
                    return SafetyResult(
                        verdict="block",
                        reason=f"azure_content_safety:{cat}:{severity}",
                    )
            return SafetyResult(verdict="allow")
        except Exception as exc:
            logger.warning("Azure Content Safety check failed: %s", exc)
            return self._handle_error("content_safety_unavailable")

    def _handle_error(self, reason: str) -> SafetyResult:
        if self._settings.safety_fail_closed:
            return SafetyResult(verdict="block", reason=reason)
        return SafetyResult(verdict="error_bypass", reason=reason)
