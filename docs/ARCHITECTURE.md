# Local deployment design
A React client uses one same-origin FastAPI service. PostgreSQL stores both prototypes. All inputs are local inventory metadata, synthetic fixtures or decisions from the demonstration resource.

```mermaid
flowchart LR
 Browser --> API[FastAPI and role checks]
 Agent --> Runtime[Signed challenge and local resource]
 API --> Inventory
 Runtime --> Inventory
 Runtime --> Events
 Inventory --> Assessment
 Events --> Assessment
 Assessment --> Findings
 Findings --> Reviews
 Reviews --> DB[(PostgreSQL)]
 Inventory --> DB
 Events --> DB
 DB --> Reports
 Reports --> Browser
```

Implementation order follows the shared identity key. Establish the schema and authentication, build inventory ingestion, evaluate evidence, persist reviewer actions, then integrate signed requests and build the dashboard. Validate each path against the traceability matrix.
