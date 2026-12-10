# Persistent records
The initial Alembic revision creates the SQL schema. UUIDs identify governance evidence. Timestamp strings are canonical UTC ISO timestamps. The source and source_id pair is unique for each identity and each event.

```mermaid
erDiagram
 ROLES ||--o{ USERS : authorizes
 USERS ||--o{ ADMIN_SESSIONS : opens
 IDENTITIES ||--|| CREDENTIALS : describes
 IDENTITIES ||--o| AGENTS : enrolls
 IDENTITIES ||--o{ RUNTIME_TICKETS : receives
 IDENTITIES ||--o{ EVENTS : generates
 IDENTITIES ||--o{ ASSESSMENTS : receives
 POLICIES ||--o{ ASSESSMENTS : governs
 ASSESSMENTS ||--o{ FACTORS : explains
 IDENTITIES ||--o{ FINDINGS : concerns
 POLICIES ||--o{ FINDINGS : versions
 RULES ||--o{ FINDINGS : identifies
 FINDINGS ||--o{ REVIEWS : retains
 USERS ||--o{ REVIEWS : records
```

Audit records retain actor, operation, subject and time. Import records retain a batch summary and operator. Runtime tickets and administrative sessions store token digests. The credential row contains type and dates. A unique finding key combines identity, rule and policy version. Repeated matching observations preserve the first detection evidence and reviewer history. Activity and assessment histories remain separate from current inventory metadata.
