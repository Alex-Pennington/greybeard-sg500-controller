# Greybeard SG-500 Controller

External, operator-supervised controller and instrumentation for the SGC SG-500 HF linear amplifier. Initial hardware: classic Arduino Nano (ATmega328P assumed, not yet identified), eight-channel relay board, factory export SG-500. Target v0.1.0: deterministic host simulation only. Disconnected relay testing belongs to M2; not a commissioned station controller.

**Status: M1 simulator available for review. No firmware, bench measurements, or approved wiring harness yet.** The SG-500's protections remain authoritative. Disabling the amplifier does not inhibit exciter RF in bypass. No automatic transmission initiation or fault reset. The operator controls all actual RF tests.

Start with [AGENTS.md](AGENTS.md), [handoff](HANDOFF.md), [requirements](docs/SPECIFICATION.md), [hardware](docs/HARDWARE.md), [protocol](docs/PROTOCOL.md), [roadmap](docs/ROADMAP.md), [verification](docs/VERIFICATION.md), [decisions](docs/DECISIONS.md), and [references](docs/REFERENCES.md). See [risk register](docs/RISKS.md) and [bench record template](docs/BENCH_RECORD.md).

## Repository layout

- `firmware/`: proposed platform-independent state machine and Nano adapter; initially empty of code.
- `host/`: [Python simulator and offline examples](host/README.md).
- `tests/`: [acceptance matrix](tests/README.md) and synthetic fixtures.
- `config/`: unverified hardware-profile example; not usable for physical control.
- `docs/`: normative design baseline, evidence and milestone gates.

This is a public repository. Keep actual serial numbers, station identifiers, authorized operational channel plans, logs and private configurations out of Git. No third-party manual copies are included. License selection is pending owner approval; no license is implied by this scaffold.
