# 03 — Threat Model

Method: STRIDE applied to every element and boundary of the data-flow diagram
(`docs/02_architecture.md`, TB1–TB4). The proposal requires **at least eight** threats mapped to
mitigations; **sixteen** are listed. Every mitigation is linked to the automated test that proves it.

## Assets
A1 uploaded evidence (may contain personal data) · A2 analysis decisions and their reproducibility ·
A3 user credentials and sessions · A4 audit trail · A5 ruleset / thresholds · A6 availability of the tool.

## Where untrusted input and users enter the system (attack surface)
Every entry point is validated **on the server** before it reaches the engine or the database.

| # | Entry point | Who controls it | Trust | Validation / control at entry | Code |
|---|---|---|---|---|---|
| E1 | Uploaded `.eml` file (`POST /api/cases`): headers, bodies, links, attachments | **External attacker** (the phisher wrote the email) | Untrusted | Size limit before and during read; `.eml` extension; binary magic-byte rejection; header-structure and required-header checks; MIME part / header / attachment limits; parsed only, never executed, rendered or fetched | `app/engine/upload.py`, `app/main.py` (Content-Length guard) |
| E2 | Uploaded file **name** | Analyst / attacker | Untrusted | Path parts stripped, characters allow-listed, length capped (path-traversal safe) | `upload.sanitize_filename` |
| E3 | Login form (`POST /api/auth/login`) | Anyone who can reach the page | Untrusted | Schema length limits, rate limit, lockout, generic errors, constant-time compare | `app/services.py::login`, `app/security.py` |
| E4 | Session cookie + `X-CSRF-Token` header on every request | Browser (could be forged by another site) | Untrusted until verified | Token looked up by SHA-256, expiry checks, CSRF check on every state change | `app/main.py::ctx`, `security.check_csrf` |
| E5 | Case notes, triage status, search box, filters, IDs in URLs | Authenticated users | Partly trusted | Pydantic schemas (types, lengths, enums), ID format check, parameterised SQL, escaped `LIKE`, note redaction | `app/schemas.py`, `app/repository.py` |
| E6 | Admin rule / threshold changes, user management, evidence purge | Admin | Trusted role, but high impact | Server-side admin check, explicit confirmation, ruleset validation, versioning, audit with diff | `services.update_rules`, `update_user`, `purge_evidence` |
| E7 | Configuration (`.env`) and files on disk (`instance/`) | Person with laptop access | Local trust | Secrets only in `.env` (git-ignored); evidence and audit integrity re-verified at every start-up | `app/config.py`, `services.integrity_report` |

What leaves the system is also controlled: the UI renders attacker text with `textContent` only, and
reports mask mailboxes, defang links and exclude message bodies (`app/engine/report.py`).

## Adversaries
* **External phisher** — controls the content of the `.eml` files that analysts upload (the main threat source).
* **Malicious or careless insider** — a viewer or analyst trying to exceed their role, or a user denying an action.
* **Local attacker** with access to the laptop's files (limited: we detect, not prevent, raw DB edits).

## Threats and mitigations

| # | STRIDE | Threat (where) | Mitigation implemented | Evidence (test) | Residual risk |
|---|---|---|---|---|---|
| T01 | Spoofing | Password guessing / brute force against `/api/auth/login` (TB1→TB2) | PBKDF2-HMAC-SHA256 (600 000 iterations, per-user salt); account lockout after 5 failures for 15 min; per-IP login rate limit; identical error for unknown user / wrong password / locked; dummy hash equalises timing | `test_account_lockout_and_admin_unlock`, `test_login_rate_limit`, `test_wrong_password_and_unknown_user_look_identical` | Low |
| T02 | Spoofing | Session theft or reuse (TB1) | 256-bit random token, stored only as SHA-256; `HttpOnly` + `SameSite=Strict`; idle expiry 30 min, absolute 8 h; logout deletes session; role change / disable revokes all sessions | `test_session_cookie_flags`, `test_idle_session_expires`, `test_logout_invalidates_session`, `test_privilege_change_revokes_sessions` | Low (no TLS on localhost; `MF_COOKIE_SECURE=true` when served over HTTPS) |
| T03 | Tampering | Cross-site request forgery against state-changing endpoints | Per-session CSRF token required in `X-CSRF-Token` header (constant-time compare) + SameSite=Strict; failures audited | `test_csrf_required_for_state_changes` | Low |
| T04 | Elevation of privilege | Viewer/analyst calling admin or analyst endpoints directly (bypassing UI) | Server-side `authorize()` on every service method; generic `E_FORBIDDEN` that does not reveal whether a record exists; attempt logged as `access.denied` | `test_admin_endpoints_denied_to_other_roles`, `test_viewer_cannot_write`, `test_unauthenticated_and_unauthorised_requests` | Low |
| T05 | Tampering | SQL injection through filters, IDs, usernames (TB2→TB4) | All SQL parameterised; dynamic column names from fixed allow-lists; `LIKE` wildcards escaped; ID format validated; Pydantic schemas with patterns and length limits; unknown fields rejected | `test_search_filter_is_injection_safe`, `test_invalid_filter_values_rejected`, `test_unknown_route_and_bad_ids_fail_safely` | Low |
| T06 | Tampering / Info. disclosure | **Stored XSS** — attacker puts `<script>` in Subject, display name or link text; analyst opens the case (TB3→TB1) | UI inserts all data with `textContent` (never `innerHTML`); CSP `script-src 'self'`, no inline scripts; HTML report escapes every value and is served with `default-src 'none'` | `test_html_report_escapes_attacker_content`, `test_security_headers_present` | Low |
| T07 | Tampering / DoS | Malicious upload: executable renamed `.eml`, oversized file, MIME bomb with thousands of parts (TB2→TB3) | Extension check, binary magic-byte check, header-block structure check, 2 MiB limit enforced **before reading** (Content-Length) and while reading; ≤200 parts, ≤500 header lines, ≤25 attachments; attachments never written to disk or executed | `test_binary_disguised_as_eml_is_rejected`, `test_oversized_upload_rejected`, `test_wrong_type_and_empty_file_rejected`, `test_file_with_no_headers_is_rejected_before_processing` | Medium (parser-level CPU cost of a crafted 2 MiB file is bounded but not zero) |
| T08 | Info. disclosure / SSRF | Analysing a link fetches it, alerting the phisher or reaching internal hosts | URLs are extracted and analysed **statically**; no HTTP client or live DNS exists in the engine; links shown as non-clickable text, defanged in reports | `test_each_misleading_link_technique_is_identified` (sockets patched to fail) | Low |
| T09 | Repudiation | Analyst denies submitting/deciding; admin denies changing a threshold | Append-only `audit_events` (SQLite triggers block UPDATE/DELETE) with SHA-256 hash chain; every decision stores ruleset version; rule changes versioned with reason and diff; analysis history kept | `test_audit_rows_cannot_be_updated_or_deleted`, `test_required_events_are_logged`, `test_rule_change_is_traceable_end_to_end` | Low |
| T10 | Tampering | Someone with disk access edits audit rows or stored evidence (TB4) | Hash chain verification (admin button + at every start-up); evidence content-addressed by SHA-256 and re-hashed before re-analysis and in the integrity report | `test_chain_detects_tampering`, `test_tampered_stored_evidence_is_detected` | Medium — detection, not prevention; deleting the newest rows plus re-chaining is possible for an attacker who also changes the code (documented limitation) |
| T11 | Info. disclosure | Stack traces, file paths or secrets returned in errors or written to logs | Global exception handlers return stable codes + reference id only; audit `details` pass through `redact_details()` (passwords/tokens removed, emails masked) | `test_internal_failure_is_safe`, `test_secrets_never_reach_the_audit_log`, `test_email_addresses_are_masked_in_audit` | Low |
| T12 | Info. disclosure | Personal data leaking through exported reports or to viewers | Reports mask mailboxes, defang URLs, exclude message bodies; viewer list hides filenames, subjects, hashes; notes auto-redact passwords, card and CNIC numbers | `test_json_report_is_sanitised`, `test_viewer_cannot_write`, `test_notes_are_added_redacted_and_append_only` | Low |
| T13 | Spoofing | Sender injects a fake `Authentication-Results: spf=pass` header to look legitimate | Only the top-most Authentication-Results (added by the final receiving server) is trusted; lower copies shown as "untrusted" | `test_injected_authentication_results_header_is_not_trusted` | Low (assumes the receiving server adds its header at the top, as RFC 8601 specifies) |
| T14 | DoS | Upload flooding by an authenticated user | Per-user upload rate limit; duplicates short-circuit by hash; measured decision latency ≈ 3 ms per message | `test_repeated_submission_is_idempotent`, `reports/evaluation.md` | Low (single-user lab tool) |
| T15 | Tampering | Clickjacking the dashboard | `frame-ancestors 'none'` + `X-Frame-Options: DENY` | `test_security_headers_present` | Low |
| T16 | Spoofing | Default / weak initial credentials | No hard-coded passwords: random first-run passwords written to a 0600 file, `must_change_password` forced; password policy (≥10 chars, letters + digits, not containing username) | `test_weak_password_rejected`, first-run behaviour in `Service.bootstrap()` | Low |

## Abuse cases considered out of scope
Production hosting, multi-machine deployment, malware sandboxing / detonation, live DNS/SPF
verification, and real external targets are explicitly out of scope in the proposal.
