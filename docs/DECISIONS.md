# Decision register

Accepted proposed baseline (owner review pending): external/no amplifier modifications; simulation-first; eight relay resource allocation; USB serial later, no network service; public repository sanitized; no license selected. A public repo does not authorize redistribution of third-party manuals.

| ID | Open decision | Required evidence / owner |
|---|---|---|
| D01 | Exact Nano and relay board | model, schematic, coil ratings, polarity, power topology; owner |
| D02 | Connector orientation and PTT/ALC ambiguity | redacted panel photos, revision, electrical characterization; qualified owner |
| D03 | Filter labels, actual range/boundaries, MANUAL behavior | verified per-unit evidence; owner |
| D04 | Reset defaults and hardware output gate | disconnected logic-analyzer traces; hardware reviewer |
| D05 | Independent exciter inhibit and RF-absence path | transceiver interface, default state, failure-mode analysis and measurements; owner |
| D06 | Remote ON/OFF header and LED/fan electrical interface | measured voltage/current and approved isolation; owner |
| D07 | Safe sequencing, required observations and timing profile | measured settling/latency and fault recovery review; owner |
| D08 | Calibration and operating power/duty-cycle envelope | instrumentation and authorized manual dummy-load results; owner |
| D09 | License and contribution policy | owner decision |
| D10 | Local UI and integration contract | station software interface requirements; later owner review |
| D11 | Firmware build stack | Nano variant confirmed; compare Arduino CLI vs PlatformIO; agent proposal after M1 |

Open decisions never silently become defaults. Mark changes with date, rationale, evidence and approver; update requirements/tests together.
