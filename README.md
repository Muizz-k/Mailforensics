# MailForensics: Email Header and Phishing Investigator

Information Security project · Proposal 40 · Class 3, Group 8

A local forensic portal that analyses saved `.eml` files for **routing, authentication, link, attachment
and impersonation indicators**. It returns an **explainable verdict** (every warning names its rule and
evidence) and keeps a **tamper-evident audit trail**, so any decision can be reproduced.

Nothing in an uploaded email is ever executed, opened, rendered as HTML or fetched from the network.

> **Assessors:** [`docs/00_rubric_checklist.md`](docs/00_rubric_checklist.md) maps every rubric criterion to its evidence.

---

## 1. Requirements
* **Python 3.10 or newer** (`python --version`). On Windows tick *"Add python.exe to PATH"* when installing.
* No Docker, database server, paid service or internet access is needed after the packages are installed.

## 2. Setup and run

### Windows: one click
Double-click **`start.bat`** in the project folder. The first time, it:
1. creates a virtual environment in `.venv` and installs `requirements.txt`,
2. creates `.env` from `.env.example`,
3. starts the server and opens the browser.

On later runs it only starts the server. Keep the black window open while using the app; closing it stops the server.

### Any OS: manual
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate        macOS / Linux:  source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
python run.py
```
The terminal prints the address, e.g. `MailForensics is starting: http://127.0.0.1:8765`.
If the configured port (`MF_PORT`, default 8765) is busy or blocked by Windows (WinError 10013), `run.py`
automatically picks the next free port and prints it.

### First sign-in
On the first start, the app creates three accounts: **admin**, **analyst** and **viewer**.
* If `.env` sets `MF_ADMIN_PASSWORD`, `MF_ANALYST_PASSWORD` and `MF_VIEWER_PASSWORD`, those are used.
* Otherwise random passwords are generated, printed once in the terminal and saved to
  `instance/FIRST_RUN_CREDENTIALS.txt`, and each user must change the password at first login.

Only stored PBKDF2 hashes are kept in the database. Additional users are created by the admin on the **Users** page.

## 3. Try it in two minutes
1. Sign in as `analyst`.
2. Drag files from `fixtures/` onto the upload box:
   * `t1_legit_statement.eml`: **clean**, score 0
   * `t1_phish_credential.eml`: **phishing**, score 100, with 12 named indicators
   * `t2_not_an_email.eml`: rejected before processing (`E_EML_STRUCTURE`)
3. Open a case, look through the tabs, add a note, and export the HTML report.
4. Sign in as `admin` (private window): Rules, Users, Audit log and Integrity.
5. Sign in as `viewer`: summaries only. Opening a full case shows *Access denied*, and the attempt is logged.

**Fresh start:** stop the server and delete the `instance/` folder (all cases, notes and the audit log are removed).

## 4. Tests and measurements
```bash
python -m pytest                                      # 87 tests → reports/test_results.md
python -m pytest --cov=app --cov=run                  # code coverage (91 %) → reports/coverage.md
python scripts/evaluate.py                            # FP / FN / precision / recall / latency → reports/evaluation.md
python scripts/make_fixtures.py                       # regenerate the synthetic test emails (deterministic)
```

## 5. Project structure
```
app/                     Layer 2 API/service + Layer 4 repository
  main.py                  HTTP endpoints, CSRF, safe error handlers, security headers
  services.py              business rules, server-side authorization, audit calls
  security.py              password hashing, sessions, CSRF, rate limiter
  repository.py            SQLite, append-only hash-chained audit log
  schemas.py, errors.py    input validation, stable error codes
  redact.py                masking / redaction helpers
  config.py                settings from environment / .env
  engine/                Layer 3 security engine (pure, unit-testable)
    upload.py              FR-1 safe upload + parsing
    timeline.py            FR-2 header timeline
    auth_results.py        FR-3 SPF/DKIM/DMARC + sender identity
    urls.py                FR-4 URL features
    attachments.py         FR-5 attachment hashes
    pipeline.py            scoring and verdict
    report.py              FR-7 report
    rules.py, domains.py   rule catalogue / look-alike helpers
static/                  Layer 1 browser interface (no frameworks, no CDN; fonts bundled)
fixtures/                Layer 5 safe synthetic test emails + labelled corpus
tests/                   pytest suite (T1–T6, T-final, authz, audit, admin, notes/report, units, startup)
scripts/                 make_fixtures, evaluate, backup, reset_password
docs/                    rubric checklist, design, architecture + diagrams, threat model, test plan,
                         guides, limitations & ethics, final report, team plan
reports/                 generated test results, coverage and evaluation metrics
run.py / start.bat       start the server (start.bat = one-click Windows setup + start)
```
FR-6 (case notes) lives in `app/services.py` (`add_note`, `set_triage`) and is shown in the *Notes* tab.

## 6. Documentation
| Document | Contents |
|---|---|
| [00 Rubric checklist](docs/00_rubric_checklist.md) | every rubric criterion → where the evidence is |
| [01 Design specification](docs/01_design_specification.md) | traceability matrix, roles, data model, input / result schemas, audit format, rule list |
| [02 Architecture](docs/02_architecture.md) | 5-layer design, data-flow diagram with trust boundaries, API |
| [03 Threat model](docs/03_threat_model.md) | assets, untrusted entry points, 16 STRIDE threats → mitigations → tests |
| [04 Test plan](docs/04_test_plan.md) | T1–T6, T-final, supporting tests, coverage, how to run |
| [05 User guide](docs/05_user_guide.md) | analyst and viewer |
| [06 Administrator guide](docs/06_admin_guide.md) | users, rules, audit, integrity, configuration, backup / recovery |
| [07 Limitations & ethics](docs/07_limitations_and_ethics.md) | |
| [08 Final report](docs/08_final_report.md) | also as PDF: `docs/MailForensics_Final_Report.pdf` |
| [10 Team plan](docs/10_team_plan.md) | member allocation, 5-week plan |

## 7. Security notes for contributors
* Never commit `.env`, `instance/`, `backups/` or `.venv/` (already in `.gitignore`).
* Demo passwords belong only in your local `.env`, never in code or documentation.
* All SQL must stay parameterised; email-derived text must be inserted in the UI with `textContent` only.

## 8. Troubleshooting
| Problem | Fix |
|---|---|
| `python` not found (Windows) | Install Python from python.org with "Add to PATH", or use `py` instead of `python` |
| `WinError 10013` / port busy | Nothing to do: `run.py` switches to a free port automatically and prints it. To pin a port, set `MF_PORT` in `.env` |
| PowerShell: "running scripts is disabled" | Use `start.bat`, or run `.venv\Scripts\python.exe run.py` directly (no activation needed) |
| Lost the first-run passwords | Stop the server, then `python scripts/reset_password.py admin` |
| Demo passwords in `.env` are ignored | They only apply when the database is new: stop the server and delete `instance/` |
| Old design still showing | Press **Ctrl+F5** in the browser |
| "Security token missing" | Reload the page (session/CSRF token expired) |
