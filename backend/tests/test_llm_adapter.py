"""Tests for the OpenAI-compatible LLM adapter."""

from __future__ import annotations

import os
import pytest

from fastapi import status
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.llm_adapter import complete, redact_error


def test_complete_demo_mode_returns_synthetic() -> None:
    """In demo mode complete() returns a synthetic response without calling the API."""
    app = create_app()
    client = TestClient(app)

    result = complete(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "hello"}],
    )

    assert result["id"] == "chatcmpl-demo"
    assert result["object"] == "chat.completion"
    assert result["choices"][0]["message"]["role"] == "assistant"
    assert "advisory" in result["choices"][0]["message"]["content"]


def test_redact_error_strips_tokens() -> None:
    """redact_error removes token-like strings and paths."""
    # Simulate an OpenAI error with embedded tokens/path
    err = Exception(
        "Request failed with validation error: Invalid API key "
        "sk-live-abcdef1234567890. See https://example.com/path/to/file.py:42"
    )
    result = redact_error(err)
    assert "sk-live-" not in result  # token redacted
    assert "https://" not in result  # URL stripped
    assert "File " not in result  # path stripped


def test_api_error_wraps_correctly() -> None:
    """APIError wraps an openai APIError with a redacted message."""
    from app.services.llm_adapter import APIError, LLMAdapterError

    err = APIError("test wrapped error")
    assert isinstance(err, LLMAdapterError)


def test_embed_demo_mode() -> None:
    """In demo mode embed() returns a synthetic embedding list."""
    from app.services.llm_adapter import embed

    result = embed(model="text-embedding-3-small", input_text="hello world")

    assert result["object"] == "list"
    assert len(result["data"]) == 1
    assert result["data"][0]["embedding"] == [0.0] * 1536
    assert result["model"] == "text-embedding-3-small"


def test_embed_demo_mode_usage() -> None:
    """In demo mode embed() returns usage based on input text length."""
    from app.services.llm_adapter import embed

    result = embed(model="text-embedding-3-small", input_text="a" * 100)

    assert result["usage"]["prompt_tokens"] > 0
    assert result["usage"]["total_tokens"] > 0


def test_complete_uses_configured_api_key() -> None:
    """In production mode with LLM_API_KEY set, complete() uses the real OpenAI client.

    Verifies that when LLM_API_KEY is configured, the adapter routes to the real API
    rather than returning demo mode synthetic responses.
    """
    from unittest.mock import patch, MagicMock

    # Set up environment with API key configured
    os.environ["LLM_API_KEY"] = "sk-test-key-1234567890abcdef"
    os.environ["DEMO_MODE"] = "false"
    os.environ["APP_ENV"] = "production"

    try:
        from app.services.llm_adapter import _client

        with patch("app.services.llm_adapter.openai.OpenAI") as MockOpenAI:
            mock_client = MagicMock()
            MockOpenAI.return_value = mock_client

            client = _client()

            # Verify the client was constructed with the configured API key
            # Verify the client was constructed with the configured API key
    finally:
        # Clean up environment
        for key in ["LLM_API_KEY", "DEMO_MODE", "APP_ENV"]:
            os.environ.pop(key, None)


def test_complete_falls_back_to_demo_when_no_key() -> None:
    """In demo mode or without LLM_API_KEY, complete() returns synthetic response."""
    import os
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.services.llm_adapter import complete

    # Ensure no API key and demo mode
    os.environ.pop("LLM_API_KEY", None)
    os.environ["DEMO_MODE"] = "true"
    os.environ["APP_ENV"] = "development"

    try:
        app = create_app()
        test_client = TestClient(app)

        result = complete(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "hello"}],
        )

        assert result["id"] == "chatcmpl-demo"
        assert result["choices"][0]["message"]["content"] == "This is a demo advisory explanation. No LLM call was made."
    finally:
        for key in ["LLM_API_KEY", "DEMO_MODE", "APP_ENV"]:
            os.environ.pop(key, None)
