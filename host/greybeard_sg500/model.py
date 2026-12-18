from collections import deque
from uuid import uuid4

from .hal import FILTERS, SIGNALS, HAL, Profile


class Controller:
    def __init__(self, hal: HAL, profile=None, *, session=None):
        self.hal = hal
        self.profile = profile if type(profile) is Profile and profile.approved() else Profile()
        self.session = session or uuid4().hex
        self.epoch = 0
        self.events = deque(maxlen=512)
        self.request = False
        self.fault = None
        self.reset()

    @property
    def now(self):
        return self.hal.clock.now

    @property
    def boot_id(self):
        return f"{self.session}-{self.epoch}"

    def reset(self):
        self.epoch += 1
        self.last_beat = self.quiet = self.match = None
        self.next_stale = self.inhibited_at = None
        self.selected = None
        self.outputs = {}
        for key, value in (("permit", False), ("ptt", False),
                           ("enabled", False), ("filter", "NONE")):
            self.write(key, value)
        self.transition("DISARMED", "RESET")

    def write(self, key, value):
        if self.outputs.get(key) != value:
            self.hal.write(key, value)
            self.outputs[key] = value

    def transition(self, state, reason):
        self.state = state
        self.since = self.now
        self.match = None
        self.events.append((self.now, state, reason))

    def observations(self):
        return {k: self.hal.read(k, self.profile.age_ms) for k in SIGNALS}

    def status(self):
        obs = self.observations()
        warnings = [k for k, v in (("TEMP", "FLASH"), ("ATTEN", True))
                    if obs[k]["valid"] and obs[k]["value"] == v]
        return dict(requested=dict(filter=self.selected, asserted=self.request),
                    commanded=self.outputs.copy(), observed=obs, fault=self.fault,
                    warnings=warnings, linked=self.last_beat is not None,
                    verified_fixture=self.profile.approved(), time_ms=self.now,
                    last_event=self.events[-1])

    def disconnect(self, reason="LINK_TIMEOUT"):
        self.last_beat = None
        self.epoch += 1
        self.stop(reason)
        self.tick()

    def stop(self, fault=None):
        if self.outputs["ptt"] and self.inhibited_at is None:
            self.inhibited_at = self.now
            self.quiet = None
        self.write("permit", False)
        if fault and not self.fault:
            self.fault = fault
            self.transition("FAULT", fault)
        elif not self.fault and self.state not in ("STOPPING", "DISARMED"):
            self.transition("STOPPING", "STOP")

    def problem(self, v):
        if v["interlock"] is False:
            return "INTERLOCK_OPEN"
        if v["trip"] or v["TEMP"] is True or v["CURR"] or v["VOLT"] or v["VSWR"]:
            return "FACTORY_FAULT"
        if not self.profile.approved():
            return "UNVERIFIED_PROFILE"
        if self.last_beat is None:
            return "LINK_TIMEOUT"
        if v["rf"] is None:
            return "RF_UNKNOWN"
        if None in v.values():
            return "STALE_OBSERVATION"
        if v["maintenance"] or v["bypass"] or not v["cooling"]:
            return "INHIBITED"
        if sum(v[f] for f in FILTERS) > 1:
            return "FEEDBACK_MISMATCH"
        if v["rf"] and self.state not in ("ACTIVE", "STOPPING", "FAULT"):
            return "UNEXPECTED_RF"
        if self.state in ("READY", "REQUESTED", "ACTIVE"):
            if not self.ready(v):
                return "FEEDBACK_MISMATCH"
            if self.state != "REQUESTED" and not self.keyed(v, self.state == "ACTIVE"):
                return "FEEDBACK_MISMATCH"
        elif self.state == "PREPARE" and not self.keyed(v, False):
            return "FEEDBACK_MISMATCH"
        return None

    @staticmethod
    def keyed(v, expected):
        return v["ptt"] is expected and v["XMT"] is expected

    @staticmethod
    def idle(v):
        return (Controller.keyed(v, False) and not v["enabled"] and not v["PWR"]
                and not v["ready"] and v["filter"] == "NONE"
                and not any(v[f] for f in FILTERS))

    def ready(self, v):
        return (v["enabled"] and v["PWR"] and v["ready"]
                and v["filter"] == self.selected and v[self.selected])

    def stable(self, matches, interval):
        if not matches:
            self.match = None
        elif self.match is None:
            self.match = self.now
        return self.match is not None and self.now - self.match >= interval

    def tick(self, *, stopping=False, safety_only=False):
        p = self.profile
        if self.last_beat is not None and self.now - self.last_beat >= p.heartbeat_ms:
            self.last_beat = None
            self.epoch += 1
            self.stop("LINK_TIMEOUT")
        obs = self.observations()
        v = {k: s["value"] if s["valid"] else None for k, s in obs.items()}
        # A new sample after a gap must not hide expiration of the previous one.
        gap = self.next_stale is not None and self.now > self.next_stale
        self.next_stale = min((self.now - s["age_ms"] + p.age_ms
                               for s in obs.values() if s["valid"]), default=None)
        if gap:
            self.quiet = self.match = None
            if self.state != "DISARMED":
                self.stop("STALE_OBSERVATION")
        issue = self.problem(v)
        if self.state != "DISARMED" and issue:
            self.stop(issue)
        elif self.state == "DISARMED":
            if v["rf"] is True:
                self.stop("UNEXPECTED_RF")
            elif issue in ("INTERLOCK_OPEN", "FACTORY_FAULT"):
                self.stop(issue)

        if stopping:
            self.stop()
        # After PTT, require a detector sample strictly newer than the stop.
        if (v["rf"] is not False or
                (self.inhibited_at is not None and
                 self.now - obs["rf"]["age_ms"] <= self.inhibited_at)):
            self.quiet = None
        elif self.quiet is None:
            self.quiet = self.now
        quiet = self.quiet is not None and self.now - self.quiet >= p.quiet_ms
        elapsed = self.now - self.since
        if self.state in ("STOPPING", "FAULT"):
            if quiet:
                self.inhibited_at = None
                self.write("ptt", False)
                self.write("enabled", False)
                self.write("filter", "NONE")
                if self.state == "STOPPING":
                    self.transition("DISARMED", "RF_CLEAR")
            elif elapsed >= p.wait_ms and not self.fault:
                self.stop("RF_STUCK")
        elif self.state in ("PREPARE", "REQUESTED"):
            if elapsed >= p.wait_ms:
                self.stop("FEEDBACK_MISMATCH")
            elif self.state == "REQUESTED":
                if self.stable(self.keyed(v, True), p.ptt_ms) and not safety_only:
                    self.transition("ACTIVE", "PTT_CONFIRMED")
                    self.write("permit", True)
            elif self.outputs["filter"] == "NONE":
                if self.stable(self.idle(v), p.break_ms) and not safety_only and quiet:
                    self.match = None
                    self.write("filter", self.selected)
                    self.write("enabled", True)
            elif self.stable(self.ready(v), p.settle_ms) and not safety_only:
                self.transition("READY", "FILTER_CONFIRMED")
        return v, quiet, issue

    def command(self, op, **args):
        releasing = op == "request" and args.get("asserted") is False
        previous_fault = self.fault
        v, quiet, issue = self.tick(stopping=op == "disarm" or releasing)
        if op == "heartbeat":
            self.last_beat = self.now
        elif op == "disarm" or releasing:
            if op == "request":
                self.request = False
        elif op == "acknowledge":
            if not previous_fault:
                return "BAD_STATE"
            if self.request:
                return "REQUEST_NOT_RELEASED"
            if issue or not quiet or not self.idle(v):
                return issue or "FEEDBACK_MISMATCH"
            self.fault = None
            self.transition("DISARMED", "ACKNOWLEDGED")
        elif op == "request" and args.get("asserted") is True:
            if self.request:
                return "REQUEST_NOT_RELEASED"
            self.request = True
            if self.fault:
                return "FAULT_LATCHED"
            if self.state != "READY":
                return "BAD_STATE"
            self.write("ptt", True)
            self.transition("REQUESTED", "EXTERNAL_REQUEST")
            self.tick()
        elif op in ("arm", "select"):
            if self.fault:
                return issue or "FAULT_LATCHED"
            if self.request:
                return "REQUEST_NOT_RELEASED"
            if self.state != "DISARMED":
                return "BAD_STATE"
            if issue or not quiet or not self.idle(v):
                return issue or "NOT_IDLE"
            if op == "select":
                if args.get("filter") not in FILTERS:
                    return "BAD_FILTER"
                self.selected = args["filter"]
            elif not self.selected:
                return "BAD_FILTER"
            else:
                self.transition("PREPARE", "ARM")
                self.tick()
        else:
            return "BAD_FRAME"
        return "OK"
