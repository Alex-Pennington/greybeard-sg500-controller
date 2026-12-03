# System specification — revision 0.1 draft

## Scope and authority

External amplifier supervisory control, independent of the transceiver, modem and ALE application. Operator or separately authorized station controller originates the transmit request; this component only evaluates permissives. No RF waveform generation, frequency plan, autonomous sounding, tuning algorithm, amplifier modification or over-the-air testing in initial scope. Manual local control is an intended later feature; it shall be subject to identical interlocks. No unattended operational release is implied.

Evidence classes: **D** documented by manufacturer, **P** proposed design requirement, **M** measured on actual unit (none yet), **U** unknown. Physical deployment requires signed hardware profile and passed bench gates. All numeric software defaults below are simulation values only, unless explicitly labeled D.

## Functional requirements

| ID | Requirement (P) |
|---|---|
| SYS-01 | Abstract all actuators and observations behind a HAL. In M1 no physical adapter exists. |
| SYS-02 | Maintain separate requested, commanded and observed amplifier state; never infer contact closure from a GPIO command. |
| SYS-03 | Boot/reset in DISARMED; outputs default inactive, TX permission false. Invalid/unverified hardware cannot arm. |
| SYS-04 | All transmit requests must be externally originated, explicit, fresh, and released before rearm. No automatic TX, retry or resume. |
| SYS-05 | Never issue a new filter command while RF presence is true or unknown; one filter at most; enforce break-before-make and observed settling. |
| SYS-06 | No TX permission unless operator armed, requested band matches verified selection, amp ready, external interlock healthy, necessary telemetry valid/fresh, and no fault. |
| SYS-07 | Deassert independent exciter permissive first on stop/fault. Do not assume bypass inhibits RF. Hold existing RF path stable pending confirmed RF cessation; loss of physical power may still drop relays and must be covered by hardware design. |
| SYS-08 | Any critical fault, stale required observation, interlock opening, link timeout or unexpected RF latches an inhibit. No automatic power cycling or fault clearing. |
| SYS-09 | Clear latch only via explicit local/operator acknowledgement after root cause cleared, request released, RF absent and safe conditions proven. Clear returns DISARMED, not ARMED. |
| SYS-10 | Capture raw LED states and validity independently of decoded fault meanings; distinguish warning (TEMP flashing, ATTEN) from confirmed trip; uncertainty is inhibit when armed. |
| SYS-11 | Report command outcome, state, reason, boot/session ID, observation age and validity. Unknown/unavailable values must never be zero-filled. |
| SYS-12 | No control path shall connect a Nano pin or relay contact to the main PA DC supply or RF path. |
| SYS-13 | Maintain independent controller power with amplifier off; physical normally-safe exciter inhibit not dependent solely on software, USB or firmware watchdog. |
| SYS-14 | No station-specific operational authorization inferred from amplifier coverage. Operator responsible for applicable authorization, RF exposure, electrical installation and emission limits. |
| SYS-15 | Required observations are determined by approved hardware profile; M1 exercises synthetic observations, not claims of actual availability. No physical arm if feedback or hardware inhibit is missing. |
| SYS-16 | Calibration identity, unit, validity and sampling age accompany analog observations. ADC saturation, unplugged sensor or implausible data cannot count as safe. |
| SYS-17 | Bypass, disable and maintenance states always inhibit transmit in initial release. Barefoot operation would require an independently reviewed later design. |
| SYS-18 | Filter range labels are frequency ranges, not SGC band numbers; exact crossover boundary and per-unit mapping remain unverified. |

## Logical state model

| State | Behavior |
|---|---|
| DISARMED | No TX permission; PA disabled when RF absent and safe; no retained arm across reset. |
| PREPARE | Explicit operator request only; external TX inhibit held; verify RF absent, break-before-make, select one logical filter and wait for observation and interlock. |
| READY | Verified selection and ready conditions; no TX permission until a fresh request. |
| REQUESTED | Evaluate external request and safety gates. Model amplifier PTT command and readiness observation only; no actual output in M1. |
| ACTIVE | Simulated TX permissive granted while request and all safety conditions remain valid. Do not change frequency/filter/enable settings. |
| STOPPING | Remove exciter permissive immediately; wait for independent RF absence; release PA PTT and change other controls only when safe. |
| FAULT | Inhibit latched; stop path maintained until RF absent. No automatic return to READY. |

Priority each tick: physical inhibit/fault and freshness checks > stop > configuration/arm > request > telemetry. Reject contradictory requests; state transitions emit reason codes. If no RF-absent confirmation, stay inhibited and report `RF_UNKNOWN` or `RF_STUCK`; do not force a timed filter change. A reset or supply failure cannot guarantee relay hold; the independent hardware safety design must resolve that hazard before M2 hardware connection.

## Measurement model

Native ALC is a positive control signal, not wattmeter data. Later instrumentation: DC voltage/current, input/forward/reflected RF power, heatsink/ambient temperature, fan state (if available). Report detector type, calibration record, sample cadence and uncertainty. Derived DC watts = V × I. RF gain and SWR only for calibrated simultaneous measurements above noise floor and within range; SWR = (1 + sqrt(Pr/Pf))/(1 - sqrt(Pr/Pf)) when 0 <= Pr < Pf. Undefined readings flagged invalid; PEP, average and carrier power not interchangeable. RF power and duty-cycle limits require separate measured qualification; do not advertise 500 W continuous digital rating.

## Nonfunctional requirements

M1: offline reproducible Python 3 standard-library tests, synthetic fixture only; design core portable to AVR later. Future firmware must have bounded serial frames, watchdog, explicit reset reason, no blocking delays and documented flash/SRAM budget. No RF communications content recorded. Hardware enable shall require an explicitly approved profile; default is unverified. The project does not certify electrical, RF exposure, regulatory or mission readiness.
