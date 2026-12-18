# Proposed protocol v0 — simulation only

Transport M1: newline-delimited ASCII JSON over stdin/stdout of simulator, no serial/network access. Future serial transport requires separate review; proposed 115200 8N1, bounded frames, no hardware port discovery. M1 line limit 512 bytes excluding newline, reject oversize and malformed frames without applying commands. JSON must be an object with `v:1`, nonnegative integer `id` and `op`; reject unknown fields/ops, noninteger timings and duplicate keys. All responses include `v`, `id` (null if unavailable), `ok`, `state`, `reason` and `boot_id`; snapshots carry observation validity/age. No replay across boots. Duplicate id in current boot: identical payload returns cached response without side effects; conflicting payload rejected. Bounded cache; old IDs outside cache rejected by monotonic high-water mark. Version mismatch returns `VERSION_UNSUPPORTED`.

| Operation | Required fields | Effect |
|---|---|---|
| hello | none | protocol/capabilities, simulation flag, boot ID |
| status | none | requested, commanded, observed, safety flags and fault latch |
| heartbeat | boot_id | refresh host liveness only; no arm or request |
| select | boot_id, filter | set logical filter intent only while disarmed/idle with RF absent |
| arm | boot_id | explicit operator request, evaluate verified synthetic profile and safety prerequisites |
| disarm | boot_id | remove permission; safe stop; no restart |
| request | boot_id, asserted (boolean) | simulate external request input; never a real RF key command |
| acknowledge | boot_id | explicit fault acknowledgement under safe conditions; return DISARMED |

Test-only clock and sensor injection live in the in-process mock HAL API, not in the future station protocol. Simulated events use integer milliseconds. Host timeout, observation freshness, break-before-make and settle intervals configurable in test fixture (not qualified defaults). Required status observation fields: value, valid, age_ms; false is distinct from unknown (null). Unknown critical signal inhibits. Proposed reason codes `OK`, `UNVERIFIED_PROFILE`, `BAD_FRAME`, `BAD_STATE`, `BAD_FILTER`, `INTERLOCK_OPEN`, `STALE_OBSERVATION`, `LINK_TIMEOUT`, `RF_UNKNOWN`, `RF_STUCK`, `UNEXPECTED_RF`, `FEEDBACK_MISMATCH`, `FAULT_LATCHED`, `REQUEST_NOT_RELEASED`, `VERSION_UNSUPPORTED`, `REPLAY`, `NOT_IMPLEMENTED`. Safety stop always prioritized, including invalid configuration. Malformed input cannot refresh heartbeat. A session restart or timeout never restores prior arm/request. Protocol is provisional; agent should document implementation deviations and test all errors. No TX content, station frequency or identifiers in frames or logs.

### M1 clarification for ID exhaustion

M1 uses unsigned 32-bit IDs. Larger values are BAD_FRAME. Reserve 4294967295
for fail-closed session termination. A schema-valid frame with that ID and
any required current boot token inhibits, rotates the session and returns
ID_EXHAUSTED without executing its operation. Begin with a low ID and use
increasing IDs. Obtain the current token with hello before resuming after
termination. Recovery still requires release, safe feedback and acknowledgement.
