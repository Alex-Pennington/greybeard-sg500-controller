# Risk register

| ID | Hazard | Mitigation / gate | Initial status |
|---|---|---|---|
| R01 | Reversed ALC/PTT or band mapping | Confirm actual unit, review harness; no assumed pinout | Critical open |
| R02 | Relay active-low startup or welded contacts | Hardware gating, bias, independent feedback and reset/power-loss tests | Critical open |
| R03 | Exciter transmits in bypass | Independent default-inhibit chain; no bypass permissive in v0 | Critical open |
| R04 | Hot switching after lost RF detector or power | Stop exciter first, require RF absence; independent hardware design for abrupt power loss | Critical open |
| R05 | Excess drive, distortion, sustained heat | Factory protections intact, rated load, measured conservative limits and cooling qualification | High open |
| R06 | High DC fault current and RF burns | Qualified installation, fuse/ampacity/grounding review, enclosed rated load, emergency stop | Critical open |
| R07 | Misinterpreted ALC/LED or stale data | Preserve raw flags, validity, calibrated isolation; no invented measurements | High open |
| R08 | RF ingress or USB reset | Shield/filters, independent inhibit, watchdog, EMC tests | High open |
| R09 | Unauthorized transmission or data leakage | Operator authorization; no station plans/content in repo; no autonomous TX | High open |
| R10 | Public repository without license | Owner choose license before external distribution or contribution | Open |
