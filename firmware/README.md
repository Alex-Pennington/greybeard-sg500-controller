# M2 Nano disconnected fixture firmware

Branch `feat/m2-nano-firmware` covers the software portion of M2.
The [physical plan](../docs/DISCONNECTED_RELAY_PLAN.md) remains blocked.
No mapping, pin polarity, station transport, serial parser, PA command or TX
permission exists in this build. Neither the example profile nor a build flag
can enable outputs. The eight indices are opaque fixture channels only.

## Build and test

From the repository root with GNU Make and a C++11 compiler, run

```sh
make -C firmware test
python3 -m unittest discover -s tests -v
```

For cross-compilation put the Arduino AVR GCC 7.3.0-atmel3.6.1-arduino7
bin directory on PATH. The [CI workflow](../.github/workflows/fixture.yml)
pins the Linux x86-64 archive and SHA-256. With the toolchain installed the
following commands run offline. There is no upload target.

```sh
make -C firmware nano
git rev-parse HEAD
```

D11 is provisional. Direct avr-g++ and avr-libc allow inspection of startup
and timer code without Arduino core initialization. Arduino CLI or PlatformIO
board profiles would require confirming the board and bootloader. This build
models only the classic ATmega328P at 16 MHz. Its ELF and disassembly stay in
firmware/build. Check the size report against 32 KiB flash less the actual
bootloader reservation and 2 KiB SRAM less stack. No heap allocation or
recursion. Stack high-water and watchdog/reset behavior still need bench proof.

## Review boundaries

- Timer1 compare provides a nominal 1 ms clock without compare pin output.
  The main loop samples it atomically and feeds a nominal one-second watchdog
  only after processing a new tick. Neither value qualifies relay timing.
  Raw MCUSR is saved before C initialization. A bootloader can mask reset cause
  or loop under watchdog reset. D04 must address this before physical use.
- The Nano always instantiates an unverified sequencer with invalid limits,
  absent inputs and an observation-only HAL. Inspect resetFlags and diagnostics
  in a halted debugger. The application never configures GPIO or a UART.
  Bootloader and external circuits can still affect pins.
- Only native tests instantiate synthetic positive limits and approval.
  A future reviewed adapter must deliver one coherent timestamped sample per
  tick, including independent contacts, isolation, RF absence, gate health,
  liveness and held input. Command events are single-use and local. Repeated,
  backward, future and stale samples fail closed. Unsigned elapsed milliseconds
  allow wrap provided service gaps stay below one counter period.
- Require release, arm, all-open break, then a fresh matching press while held.
  Opening drops demand immediately. Stable independent contact feedback and
  deadlines bound closure, hold and release. On fault demand goes to zero
  because the contacts are disconnected. Never apply this logic to a live RF
  path. The M1 RF hold sequence remains separate. Recovery needs release and
  acknowledgement followed by a new release and arm. A reboot loses volatile
  state and always starts locked. The independent physical latch must survive
  controller reset.

## M2 software evidence

With the pinned compiler and Makefile flags, avr-size reports 1,854 bytes
of program memory and 13 bytes of static SRAM. The latter excludes automatic
objects, call frames and interrupt context. Inspect build/fixture.lst after
each change. The 1 ms sampling assumption requires at least two milliseconds
between break and arm expiry and between settle and travel expiry to permit
a new sample and a transition before the exclusive deadline.

Native assertions cover SYS-01–06 and SYS-08–09 for the disconnected fixture
only, including eight logical channels, invalid indices, rollover, late and
repeated samples, contact bounce, welded feedback, changed requests, loss of
isolation, hold expiry and explicit recovery. SYS-07, SYS-12 and SYS-13 still
require independent hardware evidence. No B01 or B02 pass is implied.
