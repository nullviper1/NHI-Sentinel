# Implementation status
|Phase|Result|
|---|---|
|Research and architecture|Read V7 and the 61-page black book. Mapped FR1–FR11. Reconstructed the proxy from the documented protocol.|
|Repository and persistence|Dedicated local Git repository, SQLAlchemy entities and initial Alembic migration. Native PostgreSQL and SQLite exercised.|
|Authentication and inventory|Three roles, expiring sessions, validated records, CSV/JSON imports, local event batch import, search and editing.|
|Risk and detection|Four explained factors, unknown evidence, versioned policy, R1–R5 and persistent finding deduplication.|
|Review workflow|Assignment, note, recommendation, status, exception rationale and review date with retained history.|
|Runtime proxy|Ed25519 challenge proof, 30-second bearer session, local resource, revocation and decision logging.|
|Integration|Registration creates inventory ownership, runtime activity feeds rules, revocation updates lifecycle.|
|Dashboard and reporting|Eleven views, five live charts, paginated records, CSV and print report.|
|Validation|Eight backend tests, two component tests and a real browser journey. See TEST_RESULTS.md.|
|Deployment and handover|Docker build and Compose definitions, Windows setup, SQLite launcher, demo script and screenshots. Local Docker runtime verification remains open.|

Implementation was committed in grouped milestones. Validation records document the executed suites across those milestones.
The GitHub Actions workflow passed the full Compose and browser demonstration on Ubuntu 24.04. Verified run: https://github.com/nullviper1/NHI-Sentinel/actions/runs/48469182595
