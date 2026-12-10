# Nine-minute demonstration
Use a freshly seeded local database and the admin account. Choose a unique identifier for each new demo identity. Both browser tabs and Swagger use the same local server.

|Time|Operator action|Evidence to show|
|---|---|---|
|0:00–1:00|Sign in and open Security Overview.|100 synthetic identities. Explain how first detection and review status affect counts.|
|1:00–2:00|Search Identity Inventory for archive and open a record.|Source identifier, ownership gap and stored credential dates.|
|2:00–3:15|Add a Bot with a unique name and source ID, purpose Deployment, tier 2 and expiry 2099-01-01T00:00:00Z. Leave owner and activity blank.|Identity Details shows 42.5 points. Owner adds 30, privilege adds 12.5, expiry adds zero and activity is unknown.|
|3:15–4:20|Open the newest Missing owner finding. Assign analyst, choose Under Review and record how the sponsor will be verified.|Evidence, recommendation and historical review action.|
|4:20–5:30|In Runtime Access enroll a uniquely named agent with a sponsor. Request a token and read the local resource.|The private key stays in the browser. Token issuance and the successful read generate records.|
|5:30–6:30|Wait 30 seconds, then repeat the read. Request a fresh token, revoke the agent and repeat the read immediately.|Access is denied in both cases.|
|6:30–7:30|Find the agent in Identity Inventory, then inspect Runtime Access and Audit Logs.|Revoked lifecycle, sponsor, recorded activity and administrative decision.|
|7:30–8:30|Open Reports, download CSV and inspect print preview.|Ownership gaps, credential issues, findings and review status derive from the database.|
|8:30–9:00|Show TEST_RESULTS.md and the labelled synthetic cases.|Distinguish these executions from the original manuscript's manual observations.|

The two PNGs under screenshots were captured by a browser using the application. Rerun the journey to capture screenshots against another fresh database.
