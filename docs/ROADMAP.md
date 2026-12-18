# Milestones and release gates

No dates promised; progression is evidence-gated. Owner signs physical milestones. No live station or RF access by coding agents.

| Milestone | Deliverable | Acceptance gate | Status |
|---|---|---|---|
| M0 / design baseline | Requirements, interface evidence, risks, test plan, handoff | Owner reviews scope and decisions | Draft complete |
| M1 / v0.1.0 | Host-only deterministic simulator, protocol parser, fake HAL, CI/unit tests | All M1 tests pass offline; no device/network access; no hardware adapter | Merged in PR #1 |
| M2 / v0.2.0 | Identify hardware; Arduino firmware HAL and disconnected relay fixture | Verified GPIO polarity and inactive defaults, logic-analyzer traces, reset/brownout tests, documented resource use | Locked software build only. Physical gate blocked by D01–D04 |
| M3 / v0.3.0 | Approved amplifier interface harness, passive native telemetry, independent inhibit | Qualified hardware review; all pin/signal properties confirmed; non-RF bench signoff; no real transmission | Blocked by M2 and D05–D07 |
| M4 / v0.4.0 | Calibrated RF/DC/thermal sensing and manually supervised dummy-load characterization | Instrument evidence, conservative measured limits, waveform-independent safety checks; separate owner RF authorization | Blocked by M3 |
| M5 / v0.5.0 | Generic station adapter, local controls, read-only monitoring | Simulated integration first; fail-safe tests and physical inhibit proof, authorization and EMC review | Blocked by M4 |
| M6 / v1.0.0 | Operator-approved operational release | Documented installation, acceptance evidence, limits, recovery, safety and compliance review | Not scheduled |

## Backlog (issue-ready)

- M1-01: pure state/transition model and fake clock; SYS-01–09, 15, 17.
- M1-02: mock HAL with recorded commands and independently injected observations; SYS-02, 10–11, 16.
- M1-03: bounded protocol parser/session handling and offline CLI; protocol errors and heartbeat.
- M1-04: automated acceptance suite with randomized event order (fixed seed) and trace assertions; README reproducibility.
- M2-01: inventory and disconnected relay characterization; identify Nano/relay board and isolation.
- M2-02: portable firmware adaptation, watchdog and hardware output gate design; no station connection.
- M3-01: connector mapping/remote header signoff; resolve manual contradictions.
- M3-02: independent TX inhibit, stop sequence and fail-safe power-loss design.
- M3-03: LED pickup, raw and decoded telemetry validation.
- M4-01: calibrated external voltage/current, temperature and RF instrumentation.
- M4-02: supervised dummy-load qualification and measured safe operating envelope.
- M5-01: generic station adapter contract and simulated integration; no private frequency plans.

Definition of done: requirement IDs, test IDs, reproducible steps, actual results and limitations, reviewed decisions, commit SHA; no unresolved critical risk at physical gate.
