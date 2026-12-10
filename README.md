# NHI-Sentinel
A Non-Human Identity Governance and Risk Assessment Platform

B.Tech Cybersecurity · Symbiosis Skills and Professional University, Pune · 2026–27  
Adhitya Singh, Preetam Mishra and Armaan Shyed · Project guide Prof. Avinash Bhute

The console connects local Ed25519 access decisions to ownership, credential lifecycle, five governance rules and reviewer history. The initial inventory contains 100 fictional identities. Stored evidence drives the charts and reports.

![Security Overview from a local browser run](docs/screenshots/overview.png)

## Start with Docker Desktop on Windows
Use Linux containers with Docker Compose. From the repository root in PowerShell:

```powershell
./scripts/setup-env.ps1
docker compose up --build -d
docker compose logs -f console
```

The setup script generates local passwords once in the ignored .env file. Open http://127.0.0.1:8000 and sign in as admin using DEMO_ADMIN_PASSWORD. The analyst and auditor accounts use their corresponding entries. The first launch runs the migration and initializes the dataset. Later starts preserve the database and reviews in the sentinel_data volume. Stop with `docker compose down` and restart with `docker compose up -d`. Database credentials must match the original volume.

## SQLite development profile
Use Python 3.12, Node 22 and npm. From PowerShell at the repository root:

```powershell
python -m venv .venv
./.venv/Scripts/python -m pip install -r backend/requirements.txt
Set-Location frontend
npm ci
npm run build
Set-Location ..
./scripts/start-local.ps1 -Python (Resolve-Path .venv/Scripts/python.exe)
```

The launcher generates .env on first use, applies migrations, seeds missing records, then serves the compiled frontend and API on port 8000. Ctrl+C stops the server. SQLite data lives in backend/sentinel.db. Use a recent Chrome or Edge browser for the Ed25519 demonstration. HTTP loopback is sufficient for browser Web Crypto. The UI and API use the same origin.

## Test and demonstrate
Backend tests run from backend with `python -m pytest -q -s tests`. Frontend component tests run from frontend with `npm test`. To repeat the browser run, build the frontend, install Playwright Chromium using `npx playwright install chromium` in frontend, then run scripts/test-browser.ps1 from the root with the same Python executable. An existing Chrome executable may be supplied with -Chrome. The script uses an isolated synthetic database.

See [demonstration guide](docs/DEMO_GUIDE.md), [executed results](docs/TEST_RESULTS.md), [architecture](docs/ARCHITECTURE.md), [requirements](docs/REQUIREMENTS_TRACEABILITY.md), [schema](docs/DATABASE_SCHEMA.md), [API](docs/API_DOCUMENTATION.md), [security model](docs/SECURITY_MODEL.md), [implementation status](docs/IMPLEMENTATION_STATUS.md) and [limitations](docs/LIMITATIONS.md).

## Troubleshooting
- **Docker names a missing desktop-linux pipe.** Start Docker Desktop in the signed-in Windows session and wait for `docker info` to show a server version. The SQLite profile runs independently of Docker.
- **Only the API appears.** Build frontend/dist and start from backend, or use the launcher. The static directory is selected when the API starts.
- **Sign-in fails after editing .env.** Initialization preserves existing accounts. Use the password from the original setup. Editing an environment variable does not reset a stored password.
- **Duplicate import.** Source and source_id identify a single record. Use the edit form to change its attributes. Row numbers in import summaries count data records starting at one.
- **No new R5 signal.** The policy counts failures in its observation window. Historical findings persist after the window closes. Fresh challenges expire in 30 seconds and can be consumed once.

Exact frontend versions are in package-lock.json. Direct backend versions are pinned in backend/requirements.txt. Full Python transitive dependencies and container image digests are currently unpinned.
