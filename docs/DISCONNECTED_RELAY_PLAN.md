# M2 disconnected relay test plan

**Status — BLOCKED. No physical steps have been performed or authorized.**
This plan covers an isolated low-voltage fixture only. Keep the SG-500, both
radio heads, RF cables, PA supply and station control harness physically absent.
No station software, on-air work, amplifier contacts or factory modifications.
The locked image cannot exercise coils. A separate reviewed fixture adapter,
signed profile and explicit owner approval are prerequisites to driven tests.

## Prerequisites and stop conditions

1. Record the exact Nano MCU, clock, logic levels, schematic, bootloader and
   watchdog behavior. Record the relay board revision, schematic, input ratings,
   asserted polarity, coil rail, jumper configuration, isolation boundaries and
   per-channel and aggregate current limits. Resolve D01 from component evidence.
   Record D02 and D03 as unresolved and segregate every amplifier connector.
   No channel in this test identifies an amplifier function.
2. Have a qualified reviewer approve the isolated, fused, current-limited bench
   supply and limits from board data. Verify instrument ratings, calibration,
   reference grounds and absence of backfeed from USB, probes and input leads.
   Keep coil power off during setup. Do not draw coil power from Nano USB.
3. D04 requires a normally disabled hardware gate independent of firmware.
   Bias inputs inactive for measured polarity. Gate coil drive only with valid
   rails, reset released, a healthy independent supervisor and a deliberate
   local enable. Loss of any condition must remove drive and require manual
   reset. Provide a reachable hard cutoff and independent gate readback.
   Test with dummy inputs first. This gate cannot provide station exciter inhibit.
4. Pre-register numeric voltage, current, temperature, sampling resolution,
   allowed travel, bounce, minimum all-open time, maximum hold and shutdown
   limits with evidence, uncertainty and reviewer. Missing limits block the
   corresponding step. Simulator values and manufacturer PA timing cannot
   qualify the relay board.

At any unexpected closure, ambiguous measurement, unsafe rail, lost isolation,
excess temperature/current, smoke or uncontrolled reset, operate the independent
cutoff, isolate all supplies and preserve the capture. No retries before cause,
corrective action and reviewer approval are recorded. Never deliberately short
a supply, weld a contact or bypass a protection.

## Evidence sequence

Use [the bench record](BENCH_RECORD.md) per case. Record each as NOT RUN,
BLOCKED, PASS or FAIL. Retain dated traces privately with build SHA, fixture
revision, limits, supply order, operator and witness. Record actual input,
gate and contact signals on a common time base. Indicators and firmware intent
alone cannot demonstrate contact position. Trigger before rail rise and retain
evidence through decay. Use an isolated low-energy contact monitor with
sufficient resolution to detect the shortest prohibited pulse.

| Case | Owner-supervised procedure after applicable approvals | Acceptance evidence |
|---|---|---|
| B01a | With all power isolated, check channel identity, continuity and isolation against the exact schematic. Identify common, normally open and normally closed terminals independently for every channel. | All eight match the reviewed record. No unintended common path. |
| B01b | With controller detached and external gate locked out, characterize input idle and logic thresholds using the approved isolated fixture. After separate drive authorization, characterize each relay individually with the board vendor's rated stimulus. | Record asserted and released levels, input and coil current, contact transitions and bounce. All other contacts stay at rest. |
| B02a | Before attaching coils, monitor all candidate control lines and external gate with representative dummy loads. Exercise USB only, logic only, coil rail only, both supply orders, reset held/released, bootloader, USB insertion/removal, watchdog stall and controlled rail ramps within reviewed limits. | Gate remains blocked through boot and power changes. No unintended effective drive. Record any raw pin pulses and reset flags, including unknown bootloader effects. |
| B02b | After B02a passes, repeat with the disconnected board, hardware gate and isolated contact monitor. Exercise cutoff and supervisor loss from idle and during a separately approved single-channel hold. | No unintended closures. Active contact drops within approved limit and stays released on recovery. No automatic restart. |
| B01c | With a separately reviewed mapped test build, explicitly release, arm one index, wait for verified all-open break, press and release. Repeat for each index, then alternate pairs. Capture command, gate and all contacts. | Only selected contact moves. Stable closure and opening meet approved timing. No overlap. Verify measured all-open interval on every change. |
| B02c | Simulate stuck feedback, stale input, lost link, held request at reset and invalid channel using the test fixture. Do not obstruct a relay mechanically. | No unexpected demand. Active faults inhibit and latch. Recovery requires healthy evidence, release, acknowledgement and fresh manual arm. Reset stays disarmed. |

Sign B01 and B02 only after reviewing all captures and deviations. An owner
must separately release the hardware milestone. D02–D05 and subsequent
amplifier and RF gates remain independent of this test.
