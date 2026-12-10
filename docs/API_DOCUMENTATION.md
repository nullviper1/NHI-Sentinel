# API usage
Open /docs for interactive request schemas and /openapi.json for the machine-readable contract. Open Swagger from the same origin as the signed-in console.

|Path under /api|Method|Access and purpose|
|---|---|---|
|login, logout, me|POST, POST, GET respectively|Start, end or inspect an administrative session|
|identities|GET, POST|List, search and filter as any signed-in user. Administrator creates records.|
|identities/{id}|GET, PUT|Read a full identity and factor evidence. Administrator updates existing metadata. Use assessment_id for historical factors.|
|imports, event-imports|POST|Administrator imports supplied inventory or observations. CSV and JSON inventory batches return accepted, duplicate and rejected counts or row errors.|
|assess|POST|Administrator or analyst assesses all identities under current policy.|
|records/{collection}|GET|Paginate findings, assessments, activity, credentials or audit with limit and offset.|
|findings/{id}/reviews|GET, POST|Read review history or submit a review as administrator or analyst.|
|runtime/agents, runtime/revoke/{id}|POST|Administrator enrolls a public key and sponsor or revokes an active enrollment.|
|runtime/challenge/{id}, runtime/token|POST|Agent obtains a challenge and signs the UTF-8 challenge bytes. Submit base64 signature, challenge and identity ID.|
|runtime/resource|GET|Supply the returned access token in an Authorization Bearer header.|
|dashboard, policy|GET|Read current metrics or policy version.|
|policy|POST|Administrator appends a configuration version. Reassess to apply it.|
|reports/csv, reports/json|GET|Administrator or analyst exports a governance report.|

Lists accept a page size of 1–500. Invalid objects return 422, expired administrative sessions return 401, prohibited operations return 403, unknown resources return 404 and duplicate identifiers return 409. An inventory import can succeed with individual row errors. An event import rejects the batch on validation failure.
