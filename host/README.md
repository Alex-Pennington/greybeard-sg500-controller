# SG-500 offline simulator

Branch `feat/m1-simulator-core` targets M1 only. Use Python 3.11+ with the
standard library from the repository root. No install or build step is needed.

```sh
git rev-parse HEAD
python3 -m unittest discover -s tests -v
python3 -m host.greybeard_sg500 <<'JSON'
{"v":1,"id":1,"op":"hello"}
{"v":1,"id":2,"op":"status"}
{"v":1,"id":3,"op":"arm","boot_id":"old"}
JSON
```

Expect DISARMED for all three responses. The first advertises simulation, the
second shows unknown samples with null ages and the third rejects REPLAY.
The process generates a fresh boot token. Copy the current token in interactive
use. The CLI deliberately has no verified profile, sensor injection or clock
advance operation. It cannot arm. EOF models a disconnect.

For a deterministic positive path with injected feedback, run this from the
same directory. The first test takes the protocol through ACTIVE and release.
The second holds the PA path steady when the simulated detector fails.

```sh
python3 -m unittest discover -s tests -v -k T03_protocol -k T16_stuck
```

## In-process fixture

Use `Controller(MockHAL(), Profile(synthetic=True), session="case")` with
imports as in [the tests](../tests/test_sim.py). Supply a unique session for
each independent run if frames are shared. Each reset, disconnect or liveness
timeout rotates the token. Use `hal.inject` for one simultaneous observation
batch, then `controller.tick()` before further time or input changes. Advance
only via `hal.clock.advance(ms)`. Time is unbounded integer milliseconds,
so crossing 2³² does not wrap. A future AVR port needs separate rollover tests.
The model evaluates deadlines when called. It has no background watchdog.

- The fixed synthetic profile requires every signal listed in `hal.py`.
  Unknown filter feedback is null. The explicit disconnected selection is
  "NONE". Filter LEDs and independent selection feedback must agree.
- The fixture supplies sensor plausibility, saturation, units and calibration
  identity. No physical thresholds, derived power metrics, detector model,
  continuous-duty ratings or waveform approvals are implemented (D07–D08).
  TEMP flashing and ATTEN are warnings. Other asserted fault LEDs inhibit
  without guessing the cause of combinations.
- Start with confirmed RF absence, idle feedback and heartbeat. Select and arm
  separately. Observe the break interval, selection feedback and settling,
  then issue a fresh request and supply PTT and XMT feedback. A rejected
  assertion still represents a held request until explicitly released.
- Release or disarm ends the cycle in DISARMED after confirmed RF absence.
  Permission drops first. A fault retains its first reason and needs explicit
  acknowledgement with healthy idle feedback. Simulated reset preserves
  held input and the fault latch but forces inactive outputs. A physical reset
  could drop relays under RF. D04 and D05 remain open.
- Age is valid through the maximum inclusive. Heartbeat and feedback deadlines
  expire at equality. Fixture times are arbitrary test data. The model records
  up to 512 timestamped state events and 1,024 ordered output writes in RAM.
  A snapshot reports the latest event. There is no persistent log.

## Protocol implementation notes

See [protocol](../docs/PROTOCOL.md). Use LF termination and at most 512 ASCII
bytes before LF. A truncated final frame fails. Oversized frames are drained
in bounded chunks. The cache retains 32 schema-valid commands per boot,
including rejected operations. Identical normalized JSON returns the original
snapshot, which may be stale. Always use a new ID for current status or a new
stop. Syntax, schema, version and wrong-session errors do not consume IDs.
Additional reasons are FACTORY_FAULT, INHIBITED and NOT_IDLE. No simulation
API is connected to a transmitter, relay, serial port, network or radio driver.

After a PTT command, stop and fault handling require a fresh RF-absent sample
timestamped strictly after inhibition. The quiet interval starts with that
observation. An earlier sample cannot release the path. All protocol frames
check for interrupted settling, including malformed frames. See the protocol
for the 32-bit ID limit and ID_EXHAUSTED session termination.
