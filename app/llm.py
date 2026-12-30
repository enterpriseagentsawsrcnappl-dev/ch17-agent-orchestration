"""Model adapter: drafts a cited answer from retrieved sources.

OfflineModel is deterministic (extractive, numbered citations) and is the default; tests never need it
to be anything else. BedrockModel calls Amazon Bedrock through the Converse API when
ORCH_MODEL_PROVIDER=bedrock. Nothing here calls the network unless that provider is configured.
"""

from __future__ import annotations

import re
from typing import Any, Protocol

from app.config import Settings

NO_SOURCES = "No supporting sources were found for this question."


class ChatModel(Protocol):
    name: str

    def draft(self, question: str, hits: list[dict[str, Any]]) -> str: ...


class OfflineModel:
    """Quotes the first sentence of each source and numbers it. Same input always gives same output."""

    name = "offline-extractive-v1"

    def draft(self, question: str, hits: list[dict[str, Any]]) -> str:
        if not hits:
            return NO_SOURCES
        parts = []
        for number, hit in enumerate(hits, start=1):
            first_sentence = re.split(r"(?<=[.!?])\s", hit["excerpt"], maxsplit=1)[0]
            parts.append(f"{first_sentence} [{number}]")
        return " ".join(parts)


class BedrockModel:  # pragma: no cover - needs AWS credentials; not exercised by unit tests
    """Drafts with a Bedrock model. The prompt asks for numbered citations only."""

    name = "bedrock"

    def __init__(self, settings: Settings) -> None:
        import boto3

        self._client = boto3.client("bedrock-runtime", region_name=settings.aws_region)
        self._model_id = settings.bedrock_model_id

    def draft(self, question: str, hits: list[dict[str, Any]]) -> str:
        if not hits:
            return NO_SOURCES
        sources = "\n".join(f"[{i}] {h['title']}: {h['excerpt']}" for i, h in enumerate(hits, start=1))
        prompt = (
            "Answer the question using only the numbered sources. Cite each claim as [n]. "
            "If the sources do not answer it, say so.\n\n"
            f"Sources:\n{sources}\n\nQuestion: {question}"
        )
        resp = self._client.converse(
            modelId=self._model_id,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 300, "temperature": 0},
        )
        return resp["output"]["message"]["content"][0]["text"].strip()


def build_model(settings: Settings) -> ChatModel:
    if settings.model_provider == "bedrock":
        return BedrockModel(settings)
    return OfflineModel()
