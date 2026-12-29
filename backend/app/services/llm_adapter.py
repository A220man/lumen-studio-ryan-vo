"""OpenAI-compatible LLM adapter for opt-in advisory explanations.

This module provides a thin wrapper around the openai Python client
that normalises requests into OpenAI-compatible JSON payloads and
returns redacted error messages (no raw API keys or stack traces).
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional

import openai

from app.core.config import settings

log = logging.getLogger(__name__)


class LLMAdapterError(RuntimeError):
    """Base exception for adapter failures."""


class APIError(LLMAdapterError):
    """Wraps an OpenAI API error with a redacted message."""


def _is_demo_mode() -> bool:
    """Return True when running in demo mode (no real API calls)."""
    return getattr(settings, "demo_mode", True)


def _client() -> "openai.OpenAI":
    """Return an OpenAI client configured for the current settings."""
    # If API key is configured, use real API regardless of demo mode
    api_key = getattr(settings, "llm_api_key", None)
    if api_key:
        base_url = getattr(settings, "llm_base_url", None)
        return openai.OpenAI(api_key=api_key, base_url=base_url)
    if _is_demo_mode():
        # In demo mode we still construct a client but will short-circuit
        # actual API calls. The client is used for schema validation only.
        return openai.OpenAI(api_key="demo-key")
    # No API key and not demo mode: fallback to demo-key
    return openai.OpenAI(api_key="sk-demo")


def redact_error(error: Exception) -> str:
    """Return a user-safe error message, stripping internal details.

    The OpenAI API can return HTTP body text that includes path references,
    raw prompt tokens, or — in some configurations — partial API key leakage.
    This function strips those and returns a generic message.
    """
    msg = str(error)
    # Remove API keys in sk-* format (e.g. sk-live-abcdef1234567890)
    msg = re.sub(r"sk-[a-zA-Z0-9-]{10,}", "[REDACTED]", msg)
    # Remove any remaining long hex strings (24+ chars, no hyphens)
    msg = re.sub(r"[0-9a-fA-F]{24,}", "[REDACTED]", msg)
    msg = re.sub(r"[A-Za-z0-9+/]{48,}={0,2}", "[REDACTED]", msg)
    # Remove file paths and stack trace lines
    msg = re.sub(r"\n\s*at\s+.*", "", msg)
    # Redact URLs (http/https)
    msg = re.sub(r"https?://\S+", "[REDACTED]", msg)
    # Remove remaining file paths
    msg = re.sub(r"File\s+['\"]?[^'\"]+['\"]?\s*", "", msg)
    return msg.strip()


def complete(
    *,
    model: str,
    messages: list[Dict[str, Any]],
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """OpenAI‑compatible chat completion call.

    In demo mode returns a synthetic response without contacting the API.
    In production mode calls openai.ChatCompletion.create and redacts
    any error messages that leak PII or internal paths.
    """
    if _is_demo_mode():
        return {
            "id": "chatcmpl-demo",
            "object": "chat.completion",
            "created": int(__import__("time").time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "This is a demo advisory explanation. No LLM call was made.",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            },
        }

    client = _client()
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        # Normalise the response shape
        return {
            "id": response.id,
            "object": response.object,
            "created": response.created,
            "model": response.model,
            "choices": [
                {
                    "index": choice.index,
                    "message": {
                        "role": choice.message.role,
                        "content": choice.message.content,
                    },
                    "finish_reason": choice.finish_reason,
                }
                for choice in response.choices
            ],
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
        }
    except openai.APIError as exc:
        raise APIError(f"OpenAI API error: {redact_error(exc)}") from exc
    except openai.APIConnectionError as exc:
        raise APIError(f"Connection error: {redact_error(exc)}") from exc
    except openai.RateLimitError as exc:
        raise APIError(f"Rate limit error: {redact_error(exc)}") from exc


def embed(
    *,
    model: str,
    input_text: str,
    **kwargs: Any,
) -> Dict[str, Any]:
    """OpenAI‑compatible embedding call (thin wrapper for future use)."""
    if _is_demo_mode():
        return {
            "object": "list",
            "data": [
                {
                    "object": "embedding",
                    "embedding": [0.0] * 1536,
                    "index": 0,
                }
            ],
            "model": model,
            "usage": {
                "prompt_tokens": len(input_text.split()),
                "total_tokens": len(input_text.split()),
            },
        }

    client = _client()
    try:
        response = client.embeddings.create(model=model, input=input_text, **kwargs)
        return {
            "object": response.object,
            "data": [
                {
                    "object": "embedding",
                    "embedding": embedding.embedding,
                    "index": embedding.index,
                }
                for embedding in response.data
            ],
            "model": response.model,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "total_tokens": response.usage.total_tokens,
            },
        }
    except openai.APIError as exc:
        raise APIError(f"OpenAI API error: {redact_error(exc)}") from exc
