# Synthetic fixture manifest
The generator in backend/app/seed.py creates fixture-000 through fixture-099. The last decimal digit selects a scenario. Each scenario occurs ten times. Fixture attributes and expected labels are deterministic for a given UTC anchor. The interactive seed anchors dates to launch so that the failure window and expiry decisions are demonstrable. The source identifier is stable across runs. Database UUIDs are generated on insertion.

|Last digit|Scenario|Expected findings|
|---|---|---|
|0, 9|Owned, recent, current credential and reporting tier 1|None|
|1|Missing owner|R1|
|2|Expired credential|R2|
|3|Reliable activity 65 days before anchor|R3|
|4|Tier 4 for reporting, where cap is 1|R4|
|5|Four distinct failures in the preceding four minutes|R5|
|6|No activity observation|None, inactivity excluded|
|7|Revoked identity with retained evidence|None|
|8|No owner, expired, inactive, tier 4|R1, R2, R3, R4|

The baseline policy uses a 30-day inactivity threshold, a 15-minute failure window and a failure count strictly greater than three. Initial review bands begin at 25, 50 and 75 points. expected-labels.csv contains the per-record expected sets fixed by scenario. See TEST_RESULTS.md under docs for evaluated counts.
