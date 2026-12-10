# Security model
The trusted operator runs the service on loopback with fictional metadata. The administrative database contains scrypt password hashes with individual salts. Random session identifiers are hashed at rest, expire after one hour and use an HttpOnly SameSite=Strict cookie. Set COOKIE_SECURE=1 when serving over HTTPS. Browser requests that declare a different origin are denied for writes.

Administrators change inventory, enroll and revoke agents and version policies. Analysts and administrators assess, review and export. Auditors read inventory, evidence and history. The API enforces these roles.

V7 Table V describes seven single manual observations of an earlier in-memory service. Its public-key proof, 30-second token, subsequent issuance denial after revocation and event logging are the historical baseline. This build adds random opaque tokens, server-issued single-use challenges, protected administration, persistent events and current-state enforcement on protected access. The browser generates the demo signing key locally. Each new enrollment requires a unique source identity and a named sponsor.

```mermaid
sequenceDiagram
 participant A as Agent
 participant P as Runtime service
 participant D as Database
 A->>P: Request challenge
 P->>D: Store challenge digest and expiry
 P-->>A: Random challenge
 A->>P: Challenge and Ed25519 signature
 P->>D: Consume unexpired challenge once
 P->>P: Verify registered public key
 P->>D: Store access digest and decision
 P-->>A: 30-second bearer token
 A->>P: Read demonstration resource
 P->>D: Check session expiry and active enrollment
 P-->>A: Return resource or deny access
```

Review resolution records an administrative decision. Reviewing a finding leaves its evidence and score history intact. External remediation requires independent verification.
