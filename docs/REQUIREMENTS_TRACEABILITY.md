# Research traceability
The primary sources are the V7 manuscript and the 61-page black book, especially chapter 4 table 4.1 and chapter 6 table 6.4. This is a new implementation. Table V of V7 records seven historical manual paths. Later execution evidence belongs in TEST_RESULTS.md.

|Black book|V7|Implementation area|Acceptance case|
|---|---|---|---|
|FR1–2|III.A–B|Runtime enrollment and challenge verification|Sponsor and public key persist. A signature from another key is refused.|
|FR3–5|Tables IV–VII|Runtime session and protected resource|30-second expiry excludes equality. Revocation blocks existing sessions and new issuance.|
|FR6|III.D–E|Audit and runtime events|Log decisions and preserve them across restarts.|
|FR7|IV.B|Inventory and import|Reject contradictory dates. Source plus source ID is unique. Unknown activity stays unknown.|
|FR8|Table IX|Risk engine|Missing owner, current expiry, tier 2/4 and no activity yield 42.5.|
|FR9|Table X|Detection|Run R1–R5 against preassigned labels. Reassessment preserves finding identity.|
|FR10|IV.D|Reviews|Retain notes, reviewer, exception date and status history.|
|FR11|Table XI|Shared identity and activity tables|Register an agent, verify ownership, observe its event, revoke it and inspect retained evidence.|
|Appendices G–I|V|Evaluation and export|Trace each factor to evidence and version. Compare observed rule labels to fixed synthetic expectations.|

The build specification adds three administrative roles, report exports, a React dashboard, migrations and a Compose deployment. Each requires separate execution evidence.

## Executable references

|Requirement|Module|Executed test|
|---|---|---|
|FR1–FR5|backend/app/runtime.py|test_runtime and frontend/tests/journey.mjs|
|FR6|backend/app/runtime.py and main.py|test_review_and_audit and browser audit inspection|
|FR7|backend/app/schema.py, event_import.py and main.py|test_imports_and_worked_example|
|FR8|backend/app/governance.py|test_imports_and_worked_example, test_policy_and_unreliable_observations, test_credential_and_inactivity_boundaries|
|FR9|backend/app/governance.py|test_labelled_scenarios against fixtures/expected-labels.csv|
|FR10|backend/app/main.py|test_review_and_audit and browser review assignment|
|FR11|backend/app/runtime.py and governance.py|test_runtime and browser enrollment/revocation|
|Role enforcement and reporting|backend/app/security.py and reporting.py|test_access, test_analyst_permissions_and_session_expiry and browser CSV download|
