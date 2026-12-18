from collections import deque
from dataclasses import dataclass
from typing import Protocol

FILTERS = ("F_LOW", "F_2", "F_3", "F_4", "F_5", "F_HIGH")
LEDS = ("PWR", "XMT", "CURR", "VOLT", "VSWR", "TEMP", "ATTEN", *FILTERS)
FLAGS = ("rf", "interlock", "enabled", "ready", "ptt", "bypass", "cooling",
         "trip", "maintenance", *LEDS)
UNITS = dict(voltage="mV", current="mA", forward="mW", reflected="mW",
             drive="mW", temperature="mC")
SIGNALS = (*FLAGS, "filter", *UNITS)


@dataclass(frozen=True)
class Profile:
    # Synthetic fixture only. A hardware JSON profile is never accepted.
    synthetic: bool = False
    break_ms: int = 4
    settle_ms: int = 6
    ptt_ms: int = 3
    quiet_ms: int = 2
    heartbeat_ms: int = 100
    age_ms: int = 50
    wait_ms: int = 30

    def approved(self):
        return (self.synthetic is True
                and all(type(v) is int and v > 0 for k, v in vars(self).items()
                        if k != "synthetic")
                and self.wait_ms > max(self.break_ms + self.settle_ms,
                                       self.ptt_ms, self.quiet_ms))


@dataclass
class Clock:
    now: int = 0

    def advance(self, ms):
        if type(ms) is not int or ms < 0:
            raise ValueError("expected nonnegative integer milliseconds")
        self.now += ms


class HAL(Protocol):
    clock: Clock

    def read(self, name: str, age_limit: int) -> dict: ...
    def write(self, name: str, value: object) -> None: ...


class MockHAL:
    def __init__(self):
        self.clock = Clock()
        self.samples = {}
        self.trace = deque(maxlen=1024)

    def inject(self, name, value, *, valid=True, unit=None, calibration=None,
               saturated=False, plausible=None):
        if name not in SIGNALS:
            raise ValueError(name)
        if name in UNITS:
            # Plausibility is supplied by the fixture, never inferred from PA ratings.
            good = (type(value) is int and (value >= 0 or name == "temperature")
                    and unit == UNITS[name] and calibration == "fixture-1"
                    and saturated is False and plausible is True)
        elif name == "filter":
            good = value in ("NONE", *FILTERS)
        else:
            good = type(value) is bool or (name == "TEMP" and value == "FLASH")
        self.samples[name] = (self.clock.now, value, valid is True and good,
                              unit, calibration, saturated, plausible)

    def read(self, name, age_limit):
        if name not in self.samples:
            result = dict(value=None, valid=False, age_ms=None)
            if name in UNITS:
                result.update(unit=UNITS[name], calibration=None, saturated=None,
                              plausible=None)
            return result
        at, raw, good, unit, cal, saturated, plausible = self.samples[name]
        age = self.clock.now - at
        result = dict(value=raw if good else None, valid=good and 0 <= age <= age_limit,
                      age_ms=age)
        if name in LEDS:
            result["raw"] = raw
        if name in UNITS:
            result.update(unit=unit, calibration=cal, saturated=saturated,
                          plausible=plausible)
        return result

    def write(self, name, value):
        self.trace.append((self.clock.now, name, value))
