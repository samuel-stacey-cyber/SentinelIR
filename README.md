# SentinelIR

SentinelIR is a Python command-line log analyser for authentication-focused log data. It identifies suspicious behaviour, monitors live log activity and produces structured investigation results.

The project is being developed as a final-year cybersecurity dissertation. A separate, isolated web CTF is being built to supply controlled login activity for evaluation. It is not a web interface for SentinelIR.

# Overview

SentinelIR focuses on helping a security analyst investigate authentication-based activity such as:

- Brute-force login attempts
- Suspicious IP activity
- Successful logins after failed attempts
- Distributed user-targeting attacks
- Password spraying-style behaviour
- Live log changes during monitoring
- Generated attack scenarios for testing detections

The current dissertation work compares detection using HTTP access logs alone with detection using access logs plus application authentication logs, and studies whether evidence-linked guidance helps students plan a response.

# Project Goals

SentinelIR aims to provide a lightweight, explainable security-analysis workflow that can:

- Parse supported security log formats into a common structured representation
- Filter events for investigation
- Detect suspicious authentication behaviour
- Monitor live log files
- Persist security alerts
- Generate repeatable test scenarios
- Export investigation results
- Keep backend logic reusable behind the command-line interface

# Supported Log Sources

## SSH

SentinelIR supports SSH authentication activity including failed and successful login events.

Typical fields include:

- Timestamps
- Source IP addresses
- Username
- Authentication status
- Service
- Severity

## FTP

FTP login events are normalised into the same structured event model, and include support for anonymous-login detection.

## HTTP

HTTP parser support extracts login-oriented request information where available, including:

- Timestamps
- Source IP
- Username
- Authentication results
- HTTP method
- Request path
- Status code
- Service

Unsupported or malformed lines are ignored safely rather than being forced into an invalid event.

# Parser Design

SentinelIR separates parser identification, routing, validation, and structured event creation.

```mermaid
flowchart LR
    A[Raw Log Line] --> B[Parser Router]
    B --> C{Identify Supported Type}

    C -->|SSH| D[SSH Parser]
    C -->|FTP| E[FTP Parser]
    C -->|HTTP| F[HTTP Parser]
    C -->|Unsupported| G[Ignore Safely]

    D --> H[Validate Required Fields]
    E --> H
    F --> H

    H -->|Valid| I[Structured LogEntry]
    H -->|Malformed| G

    I --> J[Log Analyser]

    classDef boldBox stroke-width:3px,font-weight:bold;

    class A,B,C,D,E,F,G,H,I,J boldBox;

    linkStyle default stroke-width:3px;
```

## Identification

The parser router checks whether a raw line matches a supported source.

## Routing

Supported lines are routed to the dedicated SSH, FTP, or HTTP parser.

## Validation

Each parser validates the fields required to build a usable event. Missing required values result in the line being rejected safely.

## Structured Event Creation

Valid lines are converted into `LogEntry` objects so filtering, detection, reporting, and live monitoring work against a common model rather than raw text.

# Filtering Design

Filtering operates on structured log events rather than terminal output.

Supported filters include:

- Source IP
- Username
- Service
- Authentication Status
- Severity
- Time range

Filters can be combined so an investigator can narrow a dataset using more than one criterion at the same time.

```mermaid
flowchart LR
    A[Structured Log Entries] --> B[Filter Engine]

    B --> C[IP]
    B --> D[User]
    B --> E[Service]
    B --> F[Status]
    B --> G[Severity]
    B --> H[Time Range]

    C --> I[Combined Filtered Results]
    D --> I
    E --> I
    F --> I
    G --> I
    H --> I

    I --> J[CLI Reporting]
    I --> K[Structured Backend Results]

    classDef boldBox stroke-width:3px,font-weight:bold;

    class A,B,C,D,E,F,G,H,I,J,K boldBox;

    linkStyle default stroke-width:3px;
```

# Detection Design

SentinelIR uses rule-based detections to identify suspicious authentication behaviour.

Current detection categories include:

- Brute force
- Suspicious successful login following suspicious failures
- Suspicious IP activity
- User targeting
- Anonymous FTP access

Detection logic is service-aware so events from different services are not treated as one undifferentiated stream.

```mermaid
flowchart TD
    A[Structured Events] --> B[Detection Engine]

    B --> C[Brute Force]
    B --> D[Suspicious Success]
    B --> E[Suspicious IP]
    B --> F[User Targeting]
    B --> G[Anonymous FTP]

    C --> H[Detection Results]
    D --> H
    E --> H
    F --> H
    G --> H

    H --> I[Severity]
    H --> J[Live Alert State]

    J --> K{Cooldown Active?}
    K -->|Yes| L[Suppress Duplicate Alert]
    K -->|No| M[Emit Alert]

    M --> N[Terminal]
    M --> O[Persistent Alert Log]

    classDef boldBox stroke-width:3px,font-weight:bold;

    class A,B,C,D,E,F,G,H,I,J,K,L,M boldBox;

    linkStyle default stroke-width:3px;
```

## Cooldown behaviour

Live detections keep alert state so repeated events do not continuously produce duplicate alerts within the configured cooldown period.

## Persistent Alerts

Live alerts can be written to the shared application alert-log path, allowing detection history to survive beyond terminal output.

# Structured Results

The backend exposes reusable data structures that do not depend on CLI printing.

## Analysis Summary

The structured analysis summary contains:

- Total events
- Failed logins
- Successful logins
- Unique IP addresses
- Per-service totals
- Severity totals
- Detection counts

## Detection Results

The structured detection result groups:

- Brute-force findings
- Suspicious-success findings
- Suspicious-IP findings
- User-targeting findings
- Anonymous FTP findings

These models are intended for reuse by the CLI and service layer.

# Service Layer

A small service layer sits between user-facing interfaces and the existing backend.

Current service responsibilities are intentionally narrow:

| Service | Responsibility |
|---|---|
| `AnalysisService` | Coordinates analysis and structured analysis results |
| `DetectionService` | Coordinates reusable detection results |
| `FileService` | Coordinates safe input-file validation |
| `ExportService` | Coordinates safe report-export handling |

The services do not replace the existing parser, analyser, detection, or reporting code. They provide a stable interface that the CLI and future FastAPI routes can share.

# Architecture

```mermaid
flowchart TD
    A[Input Log Files] --> B[Safe File Validation]
    B --> C[Parser Router]

    C --> D[SSH Parser]
    C --> E[FTP Parser]
    C --> F[HTTP Parser]

    D --> G[Structured LogEntry]
    E --> G
    F --> G

    G --> H[Log Analyser]

    H --> I[Filtering]
    H --> J[Detection Engine]

    I --> K[Reporting]
    J --> K

    H --> L[Analysis Service]
    J --> M[Detection Service]
    B --> N[File Service]
    K --> O[Export Service]

    K --> R[CLI]
    K --> S[TXT / JSON Reports]

    H --> T[Live Monitoring]
    T --> J

    J --> U[Persistent Alerts]
    classDef boldBox stroke-width:3px,font-weight:bold;

    class A,B,C,D,E,F,G,H,I,J,K,L,M,N,O,R,S,T,U boldBox;

    linkStyle default stroke-width:3px;
```

# Safe Paths and File Validation

SentinelIR centralises project paths using `pathlib.Path`.

Shared paths cover:

- Project root
- Configuration
- Input logs
- Application logs
- Alert logs
- Reports

Input-file validation checks:

- File existence
- Regular-file status
- Supported extensions
- Readability
- Approved input directory
- Attempts to escape the configured log directory

Export validation checks report filenames and prevents output from being written outside the approved reports directory.

# CLI

The project exposes three root launch commands:

| Command | Purpose |
|---|---|
| `./analyse` | Static log analysis and investigation |
| `./monitor` | Live file monitoring and alerting |
| `./generate` | Controlled scenario generation |

## Static Analysis

`./analyse` provides the main investigation workflow.

The CLI can:

- Load supported log files
- Analyse authentication events
- View summaries and statistics
- Filter events
- Review detections
- Export results

## Live Monitoring

`./monitor` watches configured log files for new events and runs live detection logic against appended data.

## Scenario Generation

`./generate` creates controlled log activity for development, testing, and demonstration.

Supported scenario groups:
- SSH
- FTP
- HTTP
- Mixed multi-service

Scenario types include:
- Failed login
- Successful login
- Brute force
- Suspicious success
- User targeting
- Normal activity
- Mixed attack
- Anonymous FTP login where applicable

Generation can write a complete file or stream events with configured delay and append/overwrite behaviour.

## Reporting

SentinelIR provides both human-readable CLI reporting and reusable structured results.

Current reporting capabilities include:

- Investigation summaries
- Attack summaries
- Attack statistics
- Filtered results
- Detection findings
- TXT export
- JSON export

# Installation

SentinelIR provides a one-command project installer.

```bash
chmod +x install.sh analyse monitor generate run_ctf
./install.sh
```

The installer creates a project virtual environment and installs the required Python dependencies.

The project launcher scripts use the project `.venv` environment.

Manual activation is also possible:

```bash
source .venv/bin/activate
```

# Local CTF Website

See [the CTF README](ctf/README.md) for current implementation, module ownership, local commands and the milestone roadmap.

The CTF in `ctf/` is separate from the SentinelIR CLI. It provides a home page, login and logout with fictional accounts, and a protected account page. Each server start creates a new run in `instance/runs/<run-id>/inputs/`, containing `access.jsonl` and `auth.jsonl`. To record a development episode, set the same `CTF_OBSERVER_KEY` in two terminals. Start `./run_ctf` in one and run this in the other:

```bash
./.venv/bin/python -m ctf.runner benign_mistake
```

Labels are written to the run's `evaluation/` folder. Never pass that folder to a detector.

To restore the starting accounts and end existing sessions:

```bash
./.venv/bin/python -m flask --app ctf.web reset-db
```

After running the installer, install the CTF dependencies once from the repository root:

```bash
./.venv/bin/python -m pip install -e ".[ctf]"
```

Then start the website:

```bash
./run_ctf
```

This serves http://127.0.0.1:5000/ and tries to open it in your browser (this needs `curl` and `xdg-open`). Press Ctrl+C to stop. Keep it local; do not expose it to a network.

# Configuration

Runtime configuration

```text
sentinel_config.json
```

Configuration is used for values such as:

- Watched files
- Monitoring behaviour
- Alert thresholds
- Cooldown behaviour
- Detection settings

Configuration loading is centralised so interfaces do not need to duplicate path handling.

# Testing and Code Quality

SentinelIR uses:

- `pytest` for automated testing
- Flake8 for style and static checks
- Pre-commit hooks
- Python compile validation
- GitHub Actions CI
- Protected `main` branch workflows

Run the local quality checks with:

```bash
python -m compileall app ctf tests
flake8 app ctf tests
pytest
```

The GitHub Actions workflow runs quality checks on pushed branches and pull requests so changes can be validated before merging into `main`.

# Project Structure

```text
SentinelIR/
├── .github/
│   └── workflows/
│       └── ci.yml
├── app/
│   ├── cli/
│   ├── config/
│   ├── detection/
│   ├── generator/
│   ├── interaction/
│   ├── log_analyser/
│   ├── models/
│   ├── monitoring/
│   ├── parsers/
│   ├── reporting/
│   ├── runtime/
│   ├── services/
│   └── utils/
├── ctf/
│   ├── tasks/
│   ├── templates/
│   └── tests/
├── dissertation/
├── docs/
├── log_files/
├── tests/
├── .flake8
├── .gitignore
├── .pre-commit-config.yaml
├── analyse
├── generate
├── install.sh
├── monitor
├── pyproject.toml
├── pytest.ini
├── requirements.txt
├── run_ctf
├── sentinel_config.json
└── README.md
```

Generated runtime output such as application logs, reports, Python caches, virtual environments, and pytest caches is excluded from version control.

# Development Workflow

SentinelIR uses a branch-and-pull-request workflow.

Typical development flow:

```text
Issue
  ↓
Feature / fix branch
  ↓
Implementation
  ↓
Local compile + Flake8 + pytest
  ↓
Push
  ↓
GitHub Actions
  ↓
Pull request
  ↓
Protected main branch
```

This supports traceability between project issues, code changes, tests, and dissertation evidence.

# Research And Dissertation Direction

SentinelIR is also being used as the implementation artefact for a cybersecurity dissertation.

The project is being developed incrementally so software-engineering evidence can be collected alongside the implementation rather than reconstructed at the end.

The methodology will document:

- Architecture
- Implementation approach
- Testing strategy
- Traceability
- Experimental design
- Evaluation

## Evaluation Design

The evaluation is planned and has not yet been carried out.

## Synthetic Datasets

The built-in scenario generator and offline fixtures support development and regression testing. They do not replace activity captured from the website.

## Controlled CTF Dataset

The intended process is:

1. Run controlled login activity against the isolated web CTF
2. Capture HTTP access logs and application authentication logs
3. Record observed outcomes independently of the detector
4. Replay the same saved activity with access logs alone, then with both logs
5. Compare precision, recall, false alerts and misses

A second part of the study compares students' response plans with and without evidence-linked guidance.

# Roadmap

## Completed / Stable Foundation

- SSH, FTP, and HTTP parsing
- Structured event model
- Combined filtering
- Rule-based detections
- Live monitoring
- Alert cooldown
- Persistent alerts
- Scenario generation
- TXT and JSON reporting
- Shared project paths
- Safe file validation
- Structured analysis and detection results
- Small backend service layer
- Flake8 / pytest / compile checks
- GitHub Actions CI
- Branch protection and pull-request workflow

## In Progress

- Local CTF website (home page started)

## Next

- Fictional accounts, login and protected page
- Logout and reset
- HTTP access and authentication log capture
- Paired replay of website logs
- Six authentication scenarios
- Response cases and guidance
- Pilot, then formal evaluation

# Limitations

Current limitations include:

- Only SSH, FTP, and HTTP are supported as implemented parser sources
- Detections are rule-based rather than machine-learning-based
- The CTF website is at an early stage and has no login or log capture yet
- SentinelIR has no web interface; one is outside the current study
- The desktop GUI is not the primary supported interface
- Formal evaluation has not yet been carried out

# Design Principles

SentinelIR currently prioritises:

- Explainable detections
- Modular parsers
- Reusable backend logic
- Safe file handling
- Testability
- Small focused services
- Minimal duplication between interfaces
- Incremental development
- Traceable engineering decisions

SentinelIR is under active development as both a cybersecurity investigation toolkit and a final-year dissertation implementation artefact.


### CTF module layout

`ctf/web.py` remains the application factory and Flask resource root. Configuration
is in `ctf/config.py`; routes, form/session protection, database access and event
capture live in `routes/`, `security/`, `storage/` and `telemetry/` respectively.
`development/` contains the HTTP runner, development episode definitions and
separate offline fixtures. Templates and task drafts remain in their existing folders.

Existing commands (`./run_ctf`, `python -m ctf.runner`, `python -m ctf.dev_capture`,
`python -m ctf.scenario_fixture` and `python -m ctf.replay`) remain supported.
Old fixture modules are import/CLI bridges; edit implementations in
`ctf/development/fixtures/`. Tests that monkeypatch fixture internals should patch
the implementation module, not a compatibility re-export.

In the source checkout, runtime data defaults to the root `instance/` directory.
For installed deployments set `CTF_DATABASE` and `CTF_RUNS_DIR` to explicit writable
runtime locations shared with the runner. Runtime data must stay outside web-served
and committed source. This refactor does not establish participant-ready deployment.
