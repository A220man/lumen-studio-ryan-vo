"""OIDC helper utilities for Lumen Studio."""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import time
from typing import Any

from .config import settings
from .jwt import create_session_token, verify_session_token


class OIDCFlow:
    """Manage OIDC authorization code flow with PKCE and mock token exchange."""

    def __init__(self) -> None:
        # In‑memory state store; keyed by random identifier for demo
        self._states: dict[str, float] = {}
        self._code_verifiers: dict[str, float] = {}
        # Nonce store; single-use, expires after 10 min
        self._nonces: dict[str, float] = {}

    def generate_state(self) -> str:
        """Return a random state string."""
        state = secrets.token_urlsafe(32)
        self._states[state] = time.time()
        return state

    def verify_state(self, state: str | None) -> bool:
        """Validate state against stored value (expire after 10 min)."""
        if not state or state not in self._states:
            return False
        if time.time() - self._states[state] > 600:
            del self._states[state]
            return False
        return True

    def generate_pkce(self) -> tuple[str, str]:
        """Generate PKCE code verifier and code challenge (S256)."""
        verifier = secrets.token_urlsafe(48)
        sha256 = hashlib.sha256(verifier.encode()).digest()
        challenge = base64.urlsafe_b64encode(sha256).rstrip(b"=").decode()
        self._code_verifiers[verifier] = time.time()
        return verifier, challenge

    def generate_nonce(self) -> str:
        """Return a random nonce string for ID token replay protection."""
        nonce = secrets.token_urlsafe(16)
        self._nonces[nonce] = time.time()
        return nonce

    def verify_nonce(self, nonce: str | None) -> bool:
        """Validate nonce against stored value (expire after 10 min)."""
        if not nonce or nonce not in self._nonces:
            return False
        if time.time() - self._nonces[nonce] > 600:
            del self._nonces[nonce]
            return False
        return True

    def exchange_code_for_tokens(
        self,
        code: str,
        code_verifier: str,
        redirect_uri: str,
        nonce: str | None = None,
    ) -> dict[str, Any]:
        """Mock token exchange – returns a fake JWT with user info."""
        # Validate verifier (optional)
        if not self._code_verifiers.pop(code_verifier, None):
            raise ValueError("Invalid PKCE verifier")

        # Build the id_token payload, optionally including the nonce claim
        # for replay protection. In a real flow, the id_token would include
        # the nonce claim from the original authorization request.
        import json
        id_token_payload = {
            "sub": "demo-user",
            "preferred_username": "demo-user",
            "email": "demo@example.com",
            "iat": int(time.time()),
            "exp": int(time.time()) + 3600,
            "iss": "lumen-studio",
            "aud": "account",        # Keycloak audience
        }
        if nonce:
            id_token_payload["nonce"] = nonce

        # Encode the id_token as a mock JWT (without real signature for demo)
        import base64
        header_b64 = base64.urlsafe_b64encode(
            json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode()
        ).rstrip(b"=").decode()
        payload_b64 = base64.urlsafe_b64encode(
            json.dumps(id_token_payload, separators=(",", ":")).encode()
        ).rstrip(b"=").decode()
        id_token = f"{header_b64}.{payload_b64}.fake"

        # Return a minimal OpenID Connect token response.
        return {
            "access_token": "fake_access_token_" + secrets.token_hex(8),
            "token_type": "Bearer",
            "expires_in": 3600,
            "refresh_token": "fake_refresh_token_" + secrets.token_hex(8),
            "scope": "openid email",
            "id_token": id_token,
        }


    def create_session_token_from_oidc(
        self, oidc_token: dict[str, Any], user_id: str = "demo-user", role: str = "viewer"
    ) -> str:
        """Wrap OIDC claims into a session token for Lumen Studio."""
        payload = {
            "sub": oidc_token.get("sub", user_id),
            "role": role,
            "preferred_username": oidc_token.get("preferred_username", user_id),
            "email": oidc_token.get("email", ""),
        }
        return create_session_token(payload)


# Singleton instance
oidc = OIDCFlow()