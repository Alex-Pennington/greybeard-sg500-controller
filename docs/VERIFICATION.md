# Verification plan

M1 tests are software-only; they prove model behavior, not contact states or hardware safety. Every test below requires fake clock, mock observations independent of command outputs and trace assertions. A test runner must return nonzero on failure. No hardware access.

| ID | Scenario | Expected result | Requirements |
|---|---|---|---|
| T01 | Cold boot, reboot in each state, unknown profile | DISARMED, permission false, no auto arm | 03,15 |
| T02 | Arm with unknown/missing/stale observation or open interlock | Rejected; permission false | 06,08,15 |
| T03 | Valid synthetic prepare then request | No permission before all simulated feedback, explicit arm and fresh request | 04,06 |
| T04 | Select another filter, including same-filter/no-op and invalid ID | Never two commanded filters; enforce break-before-make; invalid rejected | 05,18 |
| T05 | Select/disable during RF true or unknown | Inhibit; no unsafe filter/enable change; pending stop until absence | 05,07 |
| T06 | Feedback mismatch/stuck relay or RF after stop | Permission false, latch, no blind switching | 02,07,08 |
| T07 | Interlock/fault/timeout in ACTIVE or REQUESTED | Permission drops first; safe stop trace; latch | 07,08 |
| T08 | Request held during reset or acknowledge | No rearm until request released and fresh explicit arm | 03,04,09 |
| T09 | TEMP flashing/steady, ATTEN, LED combinations and missing data | Raw preserved; warning distinguished; unknown safety data inhibits | 10,11 |
| T10 | Bad frames, oversize, duplicates, stale boot ID, unsupported version | No side effects; deterministic error/replay behavior | 11 |
| T11 | Clock at boundary, elapsed timer wrap strategy, repeated tick | Correct deadline; deterministic ordering | 05,08 |
| T12 | Missing/invalid/calibration/saturation analog values | Null/invalid; no unsafe derived metric or permissive | 16 |
| T13 | Amplifier bypass/off | No permission; never equate bypass with RF inhibit | 13,17 |
| T14 | Fixed-seed mixed events across all states | Invariants hold after every event; reproduce seed and trace | 01–09,15 |
| T15 | Host disconnect followed by reconnect | No auto rearm; old session rejected | 04,08,09 |
| T16 | Stop while RF detector unknown/stuck | Inhibit immediately; no forced switch after timeout | 07,08 |

Physical acceptance, separate owner-supervised stages only: B01 verify board and polarity with disconnected fixture; B02 record output state through reset/power loss, hardware inhibit independently proven; B03 verify connector/header identity and electrical characteristics, no RF; B04 verify optical status mapping and failure detection; B05 measure full sequencing and detector response on rated dummy load with qualified personnel, no on-air operation; B06 characterize linearity, temperature, duty-cycle and supply stability at conservative approved levels, never intentionally force protection trips; B07 review RF immunity, emergency stop, exposure and electrical installation. Each requires bench record and explicit approval. Factory rating is not a substitute for measured unit-specific data.
