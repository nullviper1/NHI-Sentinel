# Execution evidence · 10 December 2026
The seven historical manual paths in V7 Table V and black book chapter 6 are the original research observations. The following checks exercised the subsequent implementation on Windows.

|Check|Executed environment and result|
|---|---|
|Backend integration|Python 3.13.5, pytest 8.3.4, FastAPI TestClient and SQLite. Eight test functions passed.|
|Components|Vitest 3.2.4. Two React rendering checks passed for empty, unknown and escaped values.|
|Frontend production build|TypeScript and Vite completed. The main minified bundle exceeds Vite's 500 kB advisory threshold.|
|Browser workflow|Installed Chrome, Playwright 1.56.1 and a real local FastAPI server. Login, inventory creation, score explanation, finding assignment, signed access, immediate post-revocation denial, audit view, CSV download and settings passed. The journey ran against SQLite and PostgreSQL 16.16.|
|PostgreSQL persistence|Started a fresh native Windows PostgreSQL 16.16 cluster on loopback. Applied Alembic, seeded 100 records, completed the browser journey, shut down the database, restarted it and verified 102 identities and one Under Review finding.|
|Compose runtime|Windows Docker CLI available. The desktop-linux engine pipe was absent after startup attempts. Container execution on this host remains unverified.|

## Fixed synthetic labels
The backend suite compares the actual persisted finding keys for each of the 100 synthetic identities against its scenario labels. It then reruns assessment and verifies the count stays at 90 findings.

|Rule|TP|FP|FN|TN|Precision|Recall|F1|
|---|---:|---:|---:|---:|---:|---:|---:|
|R1 missing owner|20|0|0|80|1.00|1.00|1.00|
|R2 expired credential|20|0|0|80|1.00|1.00|1.00|
|R3 inactivity|20|0|0|80|1.00|1.00|1.00|
|R4 purpose mismatch|20|0|0|80|1.00|1.00|1.00|
|R5 repeated failures|10|0|0|90|1.00|1.00|1.00|

These measurements describe the versioned synthetic cases. The underlying project team supplies both rule assumptions and labels. No enterprise observations or throughput benchmarks were used.

## Coverage
The API tests check denial without login, auditor and analyst permissions, expired sessions, cross-origin writes, CSV/JSON validation, source uniqueness, repeat event delivery, the paper's 42.5-point score, known and unknown activity, time boundaries, exception rationale and review dates, dashboard totals and audit records. Runtime checks cover public-key enrollment, invalid signatures, stale and consumed challenges, token expiry, successful access, revocation and the inventory handoff. See backend/tests/test_platform.py, frontend/tests/components.test.tsx and frontend/tests/journey.mjs.

During validation a TypeScript build initially failed because the DOM iterable definitions were missing. The production build succeeded after adding the library. The first native PostgreSQL browser attempt reached the URL before the server was ready. The repeated run waited for OpenAPI readiness and completed the journey. Genuine screenshots are in docs/screenshots.
A separate run on Python 3.12.14 with freshly installed pinned requirements also passed all eight backend tests. Starlette emitted one TestClient/httpx deprecation warning. Docker Compose configuration validation completed successfully.

## GitHub Actions and Docker Compose
The [Ubuntu 24.04 run](https://github.com/nullviper1/NHI-Sentinel/actions/runs/48469182595) passed on application revision 887ec68096c4f0a6fac205e856a3eb203b1e4192. It installed dependencies on Python 3.12 and Node 22, executed the API and component tests, compiled the frontend, built the container, started PostgreSQL with Docker Compose and completed the browser demonstration. The first runner used Ubuntu 26.04, which Playwright 1.56.1 did not support. Pinning Ubuntu 24.04 corrected that environment mismatch. Windows Docker Desktop execution is still unverified.
