# SentinelIR CTF

An isolated Flask application for generating controlled web-authentication activity for the SentinelIR research project. SentinelIR's analyser and replay logic remain in [`app/`](../app/); this directory contains the website, capture tools and development activities.

## Current implementation

| Area | Implemented behaviour |
|---|---|
| Website | Flask application factory, shared templates, home and login pages, protected account page and POST-only logout. |
| Accounts | SQLite fictional accounts, unique usernames, hashed passwords and parameterised account lookup. |
| Sessions | Successful-login sessions, CSRF-protected forms, generic rejection feedback and session-epoch checks following database reset. |
| Operator commands | `init-db` seeds missing accounts; `reset-db` restores the starting accounts and invalidates existing sessions. Both commands have Flask application-context decorators. |
| Evidence capture | Separate sanitised access and authentication JSONL streams linked by run/request IDs. |
| HTTP runner | Development episodes for `successful_login`, `benign_mistake`, `below_threshold` and `repeated_failures` run against the local website. Protected-page observations are recorded separately from detector inputs. |
| Offline fixtures | Synthetic capture and six scenario categories for development/regression checks. These are not evidence that all six scenarios work through the website. |
| Replay compatibility | `python -m ctf.replay` delegates to SentinelIR's replay CLI; there is no second detector implementation here. |

The cleanup rehearsal on 8 December passed 219 tests in a disposable copy, including database CLI and HTTP-runner checks. This README update inspected the applied source; it did not rerun that suite or perform a browser walkthrough. A built-wheel installation check remains outstanding.

## Directory guide

```text
ctf/
├── web.py                  # create_app and home route; Flask resource root
├── config.py               # per-application configuration defaults
├── routes/auth.py          # login, account and logout endpoints
├── security/               # CSRF and session validity helpers
├── storage/
│   ├── database.py         # connections, account lookup, seed/reset commands
│   └── schema.sql
├── telemetry/
│   ├── writer.py           # run state, source aliases and JSONL append
│   └── hooks.py            # request hooks and authentication events
├── development/
│   ├── episodes.py         # development-only HTTP activity definitions
│   ├── http_client.py      # cookie-aware HTTP transport
│   ├── runner.py           # activity execution and separate observations
│   └── fixtures/           # offline login, capture and scenario generators
├── templates/              # base, home, login and account HTML
├── tasks/                  # draft response-planning materials
├── tests/                  # website, capture, fixture and replay checks
├── runner.py               # compatibility entry point
├── login.py                # compatibility fixture imports
├── dev_capture.py          # compatibility capture entry point
├── scenario_fixture.py     # compatibility scenario entry point
└── replay.py               # delegates to app.cli.replay
```

Edit implementations in their owning packages. The small compatibility modules retain existing commands/imports; they are not additional implementations. Tests that patch fixture internals should patch the implementation module.

## Local setup and startup

Run all commands below from the **repository root**, not from inside `ctf/`. Use Python 3.11 or newer and the project's virtual environment.

Install the CTF and test dependencies if not already installed:

```bash
.venv/bin/python -m pip install -e '.[ctf,dev]'
```

Start the local website:

```bash
./run_ctf
```

The launcher initialises the database, then serves <http://127.0.0.1:5000/>. It also attempts to open the browser using `curl` and `xdg-open`. Press Ctrl+C to stop. If browser-opening tools are unavailable, use:

```bash
.venv/bin/python -m flask --app ctf.web init-db
.venv/bin/python -m flask --app ctf.web run --host 127.0.0.1 --port 5000
```

Fictional development credentials are defined in [`storage/database.py`](storage/database.py). They are test data, not real participant accounts. Keep this development server on loopback.

### Routes

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Home/instructions |
| GET | `/login` | Login form |
| POST | `/login` | Validate token and credentials |
| GET | `/account` | Protected account page |
| POST | `/logout` | Clear the current session |

There are no public reset, log-download or evaluation-label routes.

### Configuration

| Environment variable | Default / purpose |
|---|---|
| `CTF_DATABASE` | Source-checkout default: `instance/ctf.sqlite3` at repository root. |
| `CTF_RUNS_DIR` | Source-checkout default: `instance/runs/`; server and runner must use the same location. |
| `CTF_SECRET_KEY` | Optional stable signing key; otherwise generated per application instance, invalidating old cookies across restarts. |
| `CTF_OBSERVER_KEY` | Shared server/runner key for distinguishing protected-page observation requests; required for runner use. |

For an installed deployment, use explicit writable runtime paths rather than assuming the source-checkout defaults apply. Keep secrets and runtime data outside committed and web-served directories.

## Capture a development episode

Before starting the server, set `CTF_OBSERVER_KEY` to the same private value in both terminals. Generate a value once, for example with `python -c 'import secrets; print(secrets.token_hex(32))'`, and set it locally; do not commit it. Restart the server if you change its configuration.

With the server running, use the second terminal at repository root:

```bash
.venv/bin/python -m ctf.runner successful_login
.venv/bin/python -m ctf.runner benign_mistake
```

Each invocation uses a fresh client session and prints the label-file path. Both episodes are development variants, not reserved formal evaluation data.

```text
instance/runs/<run-id>/
├── inputs/
│   ├── access.jsonl
│   └── auth.jsonl
└── evaluation/
    └── labels.jsonl
```

An application instance owns a run ID. Several episodes may share that run; invoking the runner again does not automatically start a new server run. Database reset invalidates sessions but does not rotate the running application's log run ID or delete earlier logs.

Access exports omit raw addresses, query strings, request bodies and cookies. Authentication exports record the application's decision. The runner separately observes protected-page access, and recognised observer requests are excluded from those exported streams. This does not imply the development server's terminal access log or future hosting infrastructure logs are sanitised.

**Never pass evaluation labels, scenario metadata or participant information into the detector.** HTTP status alone does not prove a successful login. Development capture now rejects malformed or changing run/request identifiers, unacknowledged observations, unexpected responses, database resets during an episode and missing or ambiguous form tokens. Formal scenario variants and frozen study rules remain later milestones.

## Replay saved inputs

Replace `RUN_ID` with the actual captured directory name. Both commands must use the **same saved access file**:

```bash
.venv/bin/python -m app.cli.replay --access instance/runs/RUN_ID/inputs/access.jsonl
.venv/bin/python -m app.cli.replay --access instance/runs/RUN_ID/inputs/access.jsonl --auth instance/runs/RUN_ID/inputs/auth.jsonl
```

The development pipeline now exercises controlled website activity → access/authentication capture → independent protected-page observation → paired access-only and combined replay. `below_threshold` verifies the non-alert boundary and `repeated_failures` verifies the first attack-to-detection cycle. Replaying the same saved files demonstrates deterministic processing; it does not create new independent observations.

## Reset and checks

**Development reset discards account-table changes and invalidates existing sessions.** Use only against disposable development state:

```bash
.venv/bin/python -m flask --app ctf.web reset-db
```

Run CTF tests, or the complete project suite:

```bash
.venv/bin/python -m pytest -q ctf/tests
.venv/bin/python -m pytest -q
```

HTTP-runner tests require permission to bind a local loopback port. Test databases and captures use temporary directories.

Before marking the website complete, also check home/navigation, incorrect and correct login, protected access, logout, two independent browser sessions and reset behaviour. Automated client checks do not replace browser evidence.

## Planned work — aligned with plan.md

The canonical development plan is maintained separately from this repository. This roadmap preserves its M0–M8 numbering; it summarises remaining outcomes rather than duplicating every checkbox. Its 8 December snapshot predates the applied cleanup and CLI repair, so old filenames and the reported CLI-context blocker should not be treated as current code state.

| Milestone | Remaining work / exit evidence |
|---|---|
| **M0 — Setup** | Maintain the agreed scope and preserve existing work; no framework selection restart is needed. |
| **M1 — Working website** | Core website behaviour, independent browser sessions, reset behaviour and packaged resource/startup acceptance are verified. Cosmetic styling remains non-critical. |
| **M2 — Web evidence** | Development capture validates run/request identity, observer acknowledgement, reset boundaries, form tokens and sanitised access/authentication separation. Formal scenario/variant freeze remains later. |
| **M3 — First attack-to-detection cycle** | `successful_login`, `benign_mistake`, `below_threshold` and `repeated_failures` have been exercised through paired replay. Threshold/window and ambiguous-auth evidence checks are automated and deterministic replay is verified. |
| **M4 — Six scenarios** | Complete the web pipeline for successful login, benign mistake, repeated failures, failures followed by success, standard multi-account guessing and slower guessing. Reserve formal variants separately from tuning and report actual episode counts/dependencies. |
| **M5 — Participant materials** | Prepare participant instructions, comparable cases A/B, counterbalanced guidance conditions, case-specific scoring, optional feedback and debrief. Reconcile procedures with approved study scope. Styling and challenges remain optional. |
| **M6 — Hosting, pilot and freeze** | Select restricted hosting, verify operational safeguards, recruit permitted pilot volunteers, pilot the complete procedure and freeze configurations/materials after a documented readiness decision. |
| **M7 — Formal evaluation** | Collect scripted and participant evidence separately; analyse errors, precision/recall and paired plan-quality measures, reporting missing evidence, limitations and null/adverse results. |
| **M8 — Dissertation and closure** | Write throughout, process withdrawals, finalise and submit the dissertation, then apply the agreed retention/deletion arrangements. |

Next priority: complete the remaining live M4 authentication scenario categories and their development detection contracts before participant-facing styling or formal evaluation preparation. Keep development, pilot and reserved formal material separate throughout.
