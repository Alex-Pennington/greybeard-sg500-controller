# Hardware and interface control — unverified, not a wiring guide

## Source baseline

[D] SGC 2007 manual §§2–3: nominal 14 VDC, 10–18 V permitted, 40 A average SSB, 90 A peak CW, up to 500 W PEP, export coverage 1.6–30 MHz. Manufacturer rates full CW power for 10 min without fan and at 50% duty with fan without time limit. Normal low-drive range 10–50 W per §7.2; 150 W maximum is not a recommended setpoint. Nominal T/R 10 ms and filter switching typically ≤15 ms are not measured end-to-end timing guarantees. Manufacturer warns about unsuitable regulated/switch-mode supplies; power subsystem review required. Separate exciter supply. Factory recommended minimum conductor 6 AWG, installation-specific fuse/ampacity/drop assessment required. See [references](REFERENCES.md).

## ACCESS and remote header evidence

| Function | Direction | Documented evidence | Status |
|---|---|---|---|
| Auxiliary | out | switched nominal +14 V, 5 A max, top position | D/U physical |
| Ground | common | chassis control ground, second position | D/U physical |
| ALC | out | positive ~1–5 V; 2007 §6.5 calls it pin 3 | D/U physical |
| PTT | in | sink to ground with front PTT switch MANUAL; 2007 §7.4 calls it pin 4 | D/U physical |
| Six filter lines | in | one active-low selection with FILTER SELECT MANUAL | D/U physical |
| FAN | separate header | three pins, optional fan power/control | D/U function/pinout |
| Remote ON/OFF | separate header | upper pair in series with front switch; jumper supplied | D/U voltage/current |
| Remote PWR LED | separate header | lower pair parallel to panel LED; bottom return | D/U voltage/current |

**Conflict:** both manuals' ordered connector prose places PTT before ALC, whereas the 1995 panel drawing and 2007 explicit pin references indicate ALC then PTT. Do not short or connect either candidate line until qualified inspection and current-limited characterization establish identity, idle voltage and sink current. The 1995 panel uses reversed band numbering relative to 2007. The older diagram suggests the same range order on the connector but it is not safe to infer wiring by label. All physical mappings remain UNVERIFIED. Front-panel AUTO/MANUAL switch changes require an amplifier power cycle per 2007 §7.2, under operator control only. Confirm actual behavior of MANUAL filter selection on the export hardware; no assumption of preselection confirmation before RF.

| Logical ID | Published range MHz | 2007 label | 1995 label |
|---|---|---|---|
| F_LOW | 1.6–2.2 | 1 | 6 |
| F_2 | 2.2–4.2 | 2 | 5 |
| F_3 | 4.2–7.7 | 3 | 4 |
| F_4 | 7.7–13.2 | 4 | 3 |
| F_5 | 13.2–23.3 | 5 | 2 |
| F_HIGH | 23.3–30 | 6 | 1 |

Published ranges overlap at endpoints; actual boundaries and low-end coverage per unit must be established. This table is not a channel plan or operating authorization. M1 uses opaque logical IDs, not automatic frequency mapping.

## Proposed eight-relay resource budget

K1–K6 logical filter commands, K7 PA PTT, K8 remote ON/OFF. Candidate Nano D2–D9 respectively (not a verified board mapping). Normally open dry contacts for documented control inputs only, subject to contact ratings, coil supply, polarity and transient/grounding review. K8 must not switch main DC. No relay contact wired to RF. All eight channels are consumed, so the **independent exciter inhibit** requires additional hardware and is a commissioning blocker. Mechanical relay timing and bounce measured; solid-state PTT may be evaluated later. Hardware default states must be proven through reset/bootloader, USB connect/disconnect, brownout and power loss. Active-low relay module could energize at reset; require hardware enable gating and inactive bias. Do not power coils from Nano USB rail without power-budget review. Verify actual Nano variant, board schematic, coil supply and isolation (JD-VCC if present).

## Observations and expansion candidates

PWR, XMT, CURR, VOLT, VSWR, TEMP, ATTEN and six filter LEDs = 13 optical channels. ALC is an adjustment, not a fourteenth LED. Optical pickup proposed before internal electrical probing; opaque shroud, verify ambient rejection, on/off/flashing capture, latency, broken-sensor detection. LED indicates controller status, not verified RF relay position. PWR output may use high-impedance isolated sensing after electrical characterization; do not assume logic voltage. Native fault indications (2007 §6.5): CURR overcurrent/imbalance; VOLT undervoltage; both invalid frequency; VSWR mismatch; CURR+VSWR input drive fault; TEMP flashing warning/solid trip; ATTEN attenuation status. Preserve raw bits and handle other combinations as unknown.

Candidate MCP23017 for digital inputs; ADS1115 for slow protected analog channels; isolated/conditioned external Hall current sensor, RF directional coupler and calibrated detector, temperature sensors, RF-presence channel independent of slow telemetry. Do not use ADS1115 alone for fast RF inhibit/PEP capture. No direct 14 V or unprotected ALC to MCU. Verify common-mode, grounding, isolation, transient suppression and RF immunity. Independent controller supply, shielded enclosure, strain relief and filtered feedthroughs. Component choices are provisional, not purchases or approved circuit designs.

## Required physical signoff

Owner supplies redacted panel/connector photos, board model and Nano model; document pin orientation, identity, voltage/current, switch positions, relay polarity and fault behavior, power-off defaults, inhibit chain, measured timing and RF detector limits. Independent qualified review and local emergency stop required. Never operate with enclosure removed; isolate high-current source before changing connections. Use rated enclosed dummy load and separate authorized manual RF test plan only after electrical gates. See `BENCH_RECORD.md`.
