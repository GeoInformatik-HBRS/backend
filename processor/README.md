# Processor backend

This is the FastAPI backend for the GeoInformatik Mängelmelder (version 1.0).
It provides two endpoints: `GET /health`, which confirms that the application is
running, and `POST /reports`, which checks a citizen's report and forwards it by
email to the responsible (mock) department. All application functions use
synchronous `def`.

## Structure

```text
processor/
├── src/
│   ├── __main__.py                # `python -m src`: starts Uvicorn from settings
│   ├── main.py                    # application that Uvicorn runs
│   ├── bootstrap/application.py   # creates the FastAPI app, CORS, routers
│   ├── bootstrap/settings.py      # all configuration (environment, .env)
│   ├── api/                       # health.py, reports.py (HTTP endpoints)
│   ├── use_cases/                 # business operations (see below)
│   ├── models/                    # Pydantic models
│   ├── data/                      # routing, mock recipients, area boundary
│   ├── templates/report_email.txt # German plain-text email template
│   └── repositories/              # data access, when storage is needed
├── tests/
├── .env.example                   # all settings with defaults; copy to .env
├── Dockerfile                     # container image (build context processor/)
├── requirements.txt
└── README.md
```

`POST /reports` runs `ProcessReportUseCase` (`src/use_cases/process_report.py`)
synchronously, in this order:

1. `ValidateLocationUseCase`: the location must be inside or on the boundary of
   Sankt Augustin.
2. `CategoryRoutingUseCase`: the category selects the department
   (`src/data/category_routing.json`).
3. `ComposeReportEmailUseCase`: builds recipient, subject and body from
   `src/data/department_recipients.json` and `src/templates/report_email.txt`.
4. `SendForwardMessageUseCase` (`src/use_cases/mail_sender.py`): sends the email
   over SMTP.

Nothing is stored. All recipients are mock addresses at `example.test`.

## Quick start

Use Python 3.11 or newer, `make`, Linux or macOS. Run these commands from the
repository root:

```bash
make local-setup
make local-run
```

`make local-setup` creates the virtual environment `processor/.venv`, installs
`processor/requirements.txt` into it and, if `processor/.env` does not exist
yet, copies `processor/.env.example` to it. That local file sets
`SMTP_MODE=log`, so nothing is emailed (see [Configuration](#configuration)).
It uses `python3`; choose another interpreter with
`make local-setup PYTHON=python3.12`.

`make local-run` starts the app with Uvicorn at `http://127.0.0.1:8000` and
reloads it when source files change. Change the address with `APP_HOST` and
`APP_PORT` in `processor/.env` or in the environment, for example
`APP_PORT=8001 make local-run`. Press `Ctrl+C` to stop it.

The Makefile uses the Linux/macOS virtual environment layout (`.venv/bin`). On
Windows, use the manual steps below.

## Install manually

Run these commands from the repository root:

```bash
cd processor
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with
`.venv\Scripts\Activate.ps1` instead of `source .venv/bin/activate`.
If your system uses `python3` instead of `python`, use `python3` to create the
virtual environment. Once activated, use `python` for the remaining commands.

FastAPI handles HTTP requests, Uvicorn runs the server, and Pydantic supports
data validation. Tests use pytest and FastAPI's TestClient, which requires httpx2.

## Start manually

From `processor/`, with the virtual environment activated:

```bash
python -m src --reload
```

The server runs at `APP_HOST:APP_PORT` (default `http://127.0.0.1:8000`). The
`--reload` option restarts it when source files change. Press `Ctrl+C` to stop
it. The container image runs the same command without `--reload`.

## Configuration

`src/bootstrap/settings.py` is the only place that reads configuration
(`ApplicationSettings`, `SmtpSettings`). Each value is taken from, in this order:

1. the process environment (for example Kubernetes `env` or `VAR=value make local-run`),
2. `processor/.env` (local development; ignored by Git and the Docker image),
3. the default.

`processor/.env.example` lists every variable with its default and allowed
values:

| Variable | Default | Allowed values |
|---|---|---|
| `APP_HOST` | `127.0.0.1` (image: `0.0.0.0`) | host name or IP address |
| `APP_PORT` | `8000` | 1–65535 |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | comma-separated origins; empty allows none |
| `SMTP_MODE` | `smtp` | `smtp` (send), `log` (local simulation) |
| `SMTP_HOST` | not set | required when `SMTP_MODE=smtp` |
| `SMTP_PORT` | `25` | 1–65535 (Mailpit: `1025`) |
| `SMTP_FROM` | `noreply@localhost` | email address |
| `SMTP_TIMEOUT` | `10` | seconds, greater than 0 |

An invalid value stops the server at startup with a message that names the
variable. In particular, `SMTP_MODE=smtp` (the default) without `SMTP_HOST`
does not start, so a deployment can never answer `204` without sending.

The frontend calls the backend through its own `/api` proxy (Vite dev server or
Nginx), so the browser does not need CORS for it. `CORS_ORIGINS` only matters
for direct browser requests to the backend.

## Email forwarding (SMTP)

With `SMTP_MODE=smtp` each report is sent to `SMTP_HOST:SMTP_PORT` as plain
SMTP without login or TLS. To deliver to a Mailpit test mailbox, for example:

```bash
SMTP_MODE=smtp SMTP_HOST=<mailpit-host> SMTP_PORT=1025 SMTP_FROM=noreply@example.test make local-run
```

Then open Mailpit's web interface to check recipient, subject and body.

**Log-only mode (local development only).** With `SMTP_MODE=log` no email is
sent. The backend only logs a warning (`Log-only mode: email was NOT sent`)
with the recipient and subject, and still answers `204`. Do not treat a report
in this mode as delivered.

## Report API

`POST /reports` with `Content-Type: application/json`:

```json
{"category": "street_damage", "description": "Beschädigte Straße", "location": {"lat": 50.7802, "lon": 7.1825}}
```

| Status | Meaning |
|---|---|
| `204` | Report forwarded (empty body). |
| `400` | `{"detail": "Unsupported category"}`, or `{"detail": "Der gewählte Standort liegt außerhalb von Sankt Augustin."}` |
| `422` | Missing or invalid input (FastAPI validation format): `description` empty or longer than 1000 characters after trimming, `location` missing, `lat`/`lon` missing, not finite or out of range. |
| `503` | Forwarding failed (SMTP error): `{"detail": "Die Meldung konnte nicht weitergeleitet werden."}` |
| `500` | Internal or configuration error. |

Try it while the server runs:

```bash
curl -i -X POST http://127.0.0.1:8000/reports -H 'Content-Type: application/json' \
  -d '{"category":"street_damage","description":"Schlagloch","location":{"lat":50.7802269,"lon":7.1825404}}'
```

## Supported area (Sankt Augustin boundary)

`src/data/sankt_augustin_boundary.geojson` is the administrative boundary of
the municipality Sankt Augustin (Amtlicher Gemeindeschlüssel `05382056`), as
one WGS84 (EPSG:4326) polygon with 1498 points and no holes, in GeoJSON
longitude/latitude order. The backend loads it at startup and refuses to start
if the file is missing or invalid.

- Source: Geobasis NRW, *Digitale Verwaltungsgrenzen NW (hohe
  Stützpunktdichte)* (DVG1), file `dvg1_EPSG25832_Shape.zip`, layer
  `dvg1gem_nw`, record `KN = 05382056`, `GN = Sankt Augustin`,
  `STAND = 2025-11-12`. Download:
  <https://www.opengeodata.nrw.de/produkte/geobasis/vkg/dvg/dvg1/>
  (file timestamp 2026-01-27, SHA-256 of the zip
  `9754ff0089f757a6a631ac4e715c2c793efa6d239aed1253a0db9afa04aca93e`).
- License: Datenlizenz Deutschland – Zero – Version 2.0
  (<https://www.govdata.de/dl-de/zero-2-0>), as listed in the Open.NRW catalog
  entry for this dataset. No attribution is required; the source is named here
  for traceability.
- Extraction: the polygon was read from the shapefile and transformed from
  ETRS89 / UTM zone 32N (EPSG:25832) to WGS84 (EPSG:4326) with pyproj
  (`Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)`; ETRS89 and
  WGS84 are treated as identical, difference below 1 m). Coordinates are
  rounded to 7 decimal places (about 1 cm). The outer ring was oriented
  counterclockwise as RFC 7946 recommends. The area is 34.2 km².
- Points on the boundary count as inside. The check is a plain point-in-polygon
  test (`src/use_cases/validate_location.py`); no external service is called.

## Check health

Open `http://127.0.0.1:8000/health` in a browser, or run this in another terminal
while the server is running:

```bash
curl -i http://127.0.0.1:8000/health
```

Expect HTTP `200 OK` with this JSON:

```json
{"status": "ok"}
```

## Run tests

From `processor/`, with the virtual environment activated:

```bash
python -m pytest
```

The tests cover the settings (defaults, `.env` and environment precedence,
invalid values), the health endpoint and CORS, category routing, email
composition, the Sankt Augustin boundary check, SMTP sending and every status
code of `POST /reports`. They use TestClient and a fake SMTP server, so you do
not need to start a server or a mailbox to run them. They ignore
`processor/.env` and your shell's settings variables (`tests/conftest.py`).

## Add a feature

Put each concrete business operation in its own class in `src/use_cases/`.
Name the class `<Action>UseCase`, for example `SubmitReportUseCase`, and give it
one primary public method, `def execute(self, ...)`. Use private helper methods
such as `_validate_input` when needed. Keep all methods synchronous.

An API endpoint can directly import and instantiate the required use case, call
`execute`, and return an HTTP response. Register any new API routers in
`src/bootstrap/application.py`.

When a use case needs data access, add an ordinary concrete repository class in
`src/repositories/`. The use case may import that class directly. Pass dependencies
through `__init__` when appropriate and construct them locally at the endpoint.
Add Pydantic models in `src/models/` when requests or responses need them.

Keep this straightforward: no base use cases, repository interfaces, global
use case registry, or dependency injection container are needed.
