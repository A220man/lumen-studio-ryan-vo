# Changelog

## 1.14.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.13.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Added (this checkpoint)
- Keycloak OIDC authorization-code login with state+nonce+PKCE
  (`auth-oidc` feature)
- OIDC callback endpoint (`GET /api/v1/oidc/callback`) with:
  - State parameter validation (single-use, CSRF protection)
  - PKCE code verifier validation (consumed after use)
  - Nonce replay protection (single-use)
  - Issuer and audience claim validation (`iss` = "lumen-studio",
    `aud` = "account")
  - RBAC role claim validation (allowed: viewer, analyst, admin)
- Token response with access_token, id_token, session_token
- RBAC role extraction and validation on data endpoints
- Test coverage: 5 tests in `backend/tests/test_oidc_callback.py`

### Fixed
- Role claim validation in OIDC callback prevents invalid role values

### Changed
- Updated `test_oidc_callback_nonce_in_id_token` to also verify nonce
  absence handling
- Enhanced `OIDCFlow.exchange_code_for_tokens` role claim support

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Fixed (this checkpoint)
- Vtable resolver regex now correctly supports nested parentheses around field
  names: `((vtable))[0]`, `(((vtable)))[1]`, etc. Previously the comment
  claimed support but the regex only allowed a single level of parentheses.

### Changed
- Updated `test_parenthesized_field_name_resolved` to verify nested
  parentheses are resolved (expects 2 matches instead of 1).

## 1.3.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Added (this checkpoint)
- `base_address` field in resolution responses (`ResolutionResponse` schema)
- Resolution create/get endpoints now include the vtable's base address
- Frontend API client types updated to include `base_address`
- Test assertions for base_address in resolution workflow tests

## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

All notable changes to Lumen Studio are recorded here.
Format follows [Keep a Changelog](https://keepachangelog.com/) and
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2025-01-01

### Added
- FastAPI backend with SQLite persistence (vtable definitions, resolutions).
- Deterministic vtable resolver: parses `FIELD[INDEX]` indirection
  patterns in decompiled C snippets and maps integer indices to function
  names from user-defined slot layouts.
- Vtable CRUD API (`POST/GET/DELETE /api/v1/vtables`).
- Resolution workflow API (`POST /api/v1/resolutions`, `GET /api/v1/resolutions`,
  `GET /api/v1/resolutions/{id}`).
- React + Vite frontend with typed API client, vtable definition form,
  resolver panel, and results list with JSON export.
- Health check and version endpoints.
- Dockerfiles (nonroot) and compose.yaml (app + Keycloak profile).
- CI workflow (pytest, vite build/test, docker buildx).
- README with install/run/test instructions, architecture diagram,
  API reference, and AI/ML evaluation notes.

### Known limitations (R1)
- Local-only demo mode; OIDC/Keycloak PKCE auth planned for R2.
- LLM advisory explanations planned for R2 (OpenAI/Anthropic/Gemini adapters).
- Only literal-integer vtable indices are resolved (no variable or
  expression indices).
- Switch/jump-table recognition beyond `FIELD[INDEX]` is deferred.

## [1.0.1] — 2025-10-23

### Added
- Hexadecimal index support in vtable resolver: `vtable[0x6]`, `vtable[0X10]`
  patterns are now recognized and resolved alongside decimal indices.
- New engine tests for hex indices (lowercase `0x` and uppercase `0X`).

### Changed
- Updated pattern regex to match both decimal and hex integer indices
  (case-insensitive `0x` prefix).

