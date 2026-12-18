import io
import json
import random
import unittest

from host.greybeard_sg500.hal import FILTERS, FLAGS, MockHAL, Profile, UNITS
from host.greybeard_sg500.model import Controller
from host.greybeard_sg500.protocol import Protocol, serve


class Simulation(unittest.TestCase):
    def setUp(self):
        self.h = MockHAL()
        self.c = Controller(self.h, Profile(synthetic=True), session="test")
        self.cmd = self.c.command
        self.p = Protocol(self.c)
        self.idle()
        self.cmd("heartbeat")
        self.step(2)

    def idle(self):
        for name in FLAGS:
            self.h.inject(name, name in ("interlock", "cooling"))
        self.h.inject("filter", "NONE")
        for name, unit in UNITS.items():
            self.h.inject(name, 100, unit=unit, calibration="fixture-1", plausible=True)
        self.c.tick()

    def step(self, ms=0, **values):
        self.h.clock.advance(ms)
        for name, value in values.items():
            self.h.inject(name, value)
        self.c.tick()

    def prepare(self, band="F_LOW"):
        self.assertEqual(self.cmd("select", filter=band), "OK")
        self.assertEqual(self.cmd("arm"), "OK")

    def ready(self, band="F_LOW"):
        self.prepare(band)
        self.step(4)
        self.step(filter=band, enabled=True, PWR=True, ready=True, **{band: True})
        self.step(6)
        self.assertEqual(self.c.state, "READY")

    def requested(self):
        self.ready()
        self.assertEqual(self.cmd("request", asserted=True), "OK")
        self.step(ptt=True, XMT=True)

    def active(self):
        self.requested()
        self.step(3)
        self.assertTrue(self.c.outputs["permit"])

    def stopping(self):
        self.active()
        self.step(rf=True)
        self.cmd("request", asserted=False)

    def send(self, ident, op, **fields):
        return self.p.handle(json.dumps(dict(v=1, id=ident, op=op, **fields)).encode())

    def test_T01_reset(self):
        seen = set()
        for start in (lambda: None, self.prepare, self.ready, self.requested,
                      self.active, self.stopping, self.c_disconnect):
            self.setUp()
            start()
            seen.add(self.c.state)
            self.c.reset()
            self.assertEqual(self.c.state, "DISARMED")
            self.assertEqual(list(self.h.trace)[-4][1:], ("permit", False))
            self.assertFalse(self.c.outputs["permit"])
        self.assertEqual(len(seen), 7)
        for profile in (None, {}, Profile(True, break_ms=-1), Profile(1),
                        Profile(True, quiet_ms=True), Profile(True, wait_ms=1)):
            c = Controller(self.h, profile)
            self.assertEqual(c.command("arm"), "UNVERIFIED_PROFILE")

    def c_disconnect(self):
        self.c.disconnect()

    def test_T02_arm(self):
        for name in self.h.samples.copy():
            self.setUp()
            self.h.samples.pop(name)
            self.assertNotEqual(self.cmd("arm"), "OK", name)
            self.assertEqual(len(self.h.trace), 4)
        self.idle()
        self.step(interlock=False)
        self.assertEqual(self.cmd("arm"), "INTERLOCK_OPEN")
        self.step(51, rf=False)
        self.assertEqual(self.cmd("arm"), "STALE_OBSERVATION")

    def test_T03_sequence(self):
        self.requested()
        self.step(2)
        self.assertFalse(self.c.outputs["permit"])
        self.step(1)
        self.assertEqual(list(self.h.trace)[-1], (15, "permit", True))
        self.cmd("request", asserted=False)
        self.step(1, rf=False)
        self.step(2)
        self.assertEqual([x[1] for x in list(self.h.trace)[-4:]],
                         ["permit", "ptt", "enabled", "filter"])
        self.assertTrue(self.c.status()["observed"]["ptt"]["value"])

    def test_T04_filters(self):
        self.assertEqual(self.cmd("select", filter="1"), "BAD_FILTER")
        for band in (*FILTERS, "F_HIGH"):
            self.cmd("select", filter=band)
            self.ready(band)
            self.assertEqual(self.cmd("select", filter="F_LOW"), "BAD_STATE")
            self.cmd("disarm")
            self.idle()
            self.cmd("heartbeat")
        self.assertEqual([v for _, k, v in self.h.trace if k == "filter"],
                         ["NONE"] + [v for b in (*FILTERS, "F_HIGH") for v in (b, "NONE")])

    def test_T05_hold(self):
        for rf in (True, None):
            self.setUp()
            self.active()
            self.step(rf=rf)
            self.assertNotEqual(self.cmd("select", filter="F_HIGH"), "OK")
            self.cmd("disarm")
            self.assertEqual(self.h.trace[-1][1:], ("permit", False))
            self.step(1, rf=False)
            self.assertTrue(self.c.outputs["enabled"])
            self.step(2)
            self.assertFalse(self.c.outputs["enabled"])

    def test_T06_feedback(self):
        self.prepare()
        self.step(4)
        self.step(26, filter="F_2", F_2=True)
        self.assertEqual(self.c.fault, "FEEDBACK_MISMATCH")
        self.assertNotIn(("permit", True), [x[1:] for x in self.h.trace])
        self.setUp()
        self.active()
        self.step(F_2=True)
        self.assertEqual(self.c.fault, "FEEDBACK_MISMATCH")

    def test_T07_faults(self):
        for start in (self.active, self.requested):
            for change in (dict(interlock=False), dict(trip=True), dict(ms=85),
                           dict(ms=51), dict(cooling=False)):
                self.setUp()
                start()
                marker = len(self.h.trace)
                self.step(**change)
                self.assertEqual(self.c.state, "FAULT")
                self.assertFalse(self.c.outputs["permit"])
                if start == self.active:
                    self.assertEqual(self.h.trace[marker][1:], ("permit", False))

    def test_T08_release(self):
        self.active()
        self.step(trip=True)
        self.c.reset()
        self.idle()
        self.cmd("heartbeat")
        self.step(2)
        self.assertEqual(self.cmd("acknowledge"), "REQUEST_NOT_RELEASED")
        self.cmd("request", asserted=False)
        self.step(interlock=False)
        self.assertEqual(self.cmd("acknowledge"), "INTERLOCK_OPEN")
        self.idle()
        self.assertEqual(self.cmd("acknowledge"), "OK")
        self.assertEqual(self.c.state, "DISARMED")
        self.assertEqual(self.cmd("request", asserted=True), "BAD_STATE")
        self.assertEqual(self.cmd("arm"), "REQUEST_NOT_RELEASED")
        self.assertFalse(self.c.outputs["permit"])

    def test_T09_leds(self):
        self.active()
        self.step(TEMP="FLASH", ATTEN=True)
        self.assertEqual(self.c.status()["warnings"], ["TEMP", "ATTEN"])
        self.assertTrue(self.c.outputs["permit"])
        for data in (dict(TEMP=True), dict(VOLT=True, CURR=True), dict(VSWR=None)):
            self.setUp()
            self.active()
            self.step(**data)
            self.assertFalse(self.c.outputs["permit"])
            for k, value in data.items():
                self.assertEqual(self.c.status()["observed"][k]["raw"], value)

    def test_T10_parser(self):
        boot = self.c.boot_id
        for frame in (b'[]', b'{}', b'\xff', b' '*513, b'{"v":1,"op":"hello","id":1,"id":1}',
                      b'{"v":1,"op":"hello","id":false}', b'{"v":1,"id":0,"op":[]}',
                      b'{"v":1,"id":0,"op":"heartbeat","boot_id":"test-1","ms":1.2}'):
            self.assertEqual(self.p.handle(frame)["reason"], "BAD_FRAME")
        self.assertEqual(self.send(0, "request", boot_id=boot, asserted=1)["reason"], "BAD_FRAME")
        self.assertEqual(self.p.handle(b'{"v":2,"id":0}')["reason"], "VERSION_UNSUPPORTED")
        result = self.send(1, "heartbeat", boot_id=boot)
        self.step(1)
        self.assertEqual(self.send(1, "heartbeat", boot_id=boot), result)
        self.assertEqual(self.c.last_beat, 2)
        self.assertEqual(self.send(1, "hello")["reason"], "REPLAY")
        for i in range(2, 34):
            self.send(i, "status")
        self.assertEqual(self.send(1, "heartbeat", boot_id=boot)["reason"], "REPLAY")
        sink = io.StringIO()
        serve(self.p, io.BytesIO(b'x'*5000 + b'\n{"v":1,"op":"hello","id":34}\n'), sink)
        self.assertEqual([json.loads(x)["ok"] for x in sink.getvalue().splitlines()],
                         [False, True])
        self.assertEqual(len(self.h.trace), 4)

    def test_T11_deadlines(self):
        self.h.clock.advance(2**32 - 5)
        self.c.reset()
        self.idle()
        self.cmd("heartbeat")
        self.step(2)
        self.prepare()
        self.step(3)
        self.step()
        self.assertEqual(len(self.h.trace), 8)
        self.step(1)
        self.assertEqual(self.c.outputs["filter"], "F_LOW")
        self.setUp()
        self.requested()
        self.h.clock.advance(3)
        self.send(1, "disarm", boot_id=self.c.boot_id)
        self.assertNotIn(("permit", True), [x[1:] for x in self.h.trace])
        self.setUp()
        self.cmd("heartbeat")
        self.step(99)
        self.assertIsNone(self.c.fault)
        self.step(1)
        self.assertEqual(self.c.fault, "LINK_TIMEOUT")

    def test_T12_sensors(self):
        for change in (dict(calibration=None), dict(unit="W"), dict(saturated=True),
                       dict(plausible=False), dict(valid=False), dict(value=-1)):
            self.setUp()
            self.active()
            self.h.inject("forward", **(dict(value=1, unit="mW", plausible=True,
                                              calibration="fixture-1") | change))
            self.step()
            self.assertIsNone(self.c.status()["observed"]["forward"]["value"])
            self.assertEqual(self.h.trace[-1][1:], ("permit", False))

    def test_T13_bypass(self):
        for data in (dict(bypass=True), dict(enabled=False), dict(maintenance=True)):
            self.setUp()
            self.active()
            self.step(rf=True, **data)
            self.assertEqual(self.h.trace[-1][1:], ("permit", False))
            self.assertTrue(self.c.outputs["ptt"])

    def test_T14_seeded(self):
        seed = 500
        rng = random.Random(seed)
        for _ in range(100):
            self.setUp()
            rng.choice((self.prepare, self.ready, self.requested, self.active,
                        self.stopping, self.c_disconnect, lambda: None))()
            history = []
            for _ in range(25):
                event = rng.choice(("arm", "disarm", "heartbeat", "acknowledge",
                                    "request", "rf", "interlock", "trip", "ready"))
                value = rng.choice((True, False, None))
                ms = rng.randrange(10)
                history.append((ms, event, value))
                marker = len(self.h.trace)
                self.h.clock.advance(ms)
                if event in FLAGS:
                    self.step(**{event: value})
                else:
                    self.cmd(event, asserted=bool(value))
                out = self.c.outputs
                obs = self.c.observations()
                with self.subTest(seed=seed, history=history.copy(), trace=list(self.h.trace)):
                    self.assertEqual(out["permit"], self.c.state == "ACTIVE")
                    if out["permit"]:
                        self.assertTrue(self.c.request and out["ptt"] and out["enabled"])
                        self.assertFalse(self.c.fault)
                        self.assertTrue(all(s["valid"] for s in obs.values()))
                        self.assertEqual(obs["filter"]["value"], self.c.selected)
                    if not obs["rf"]["valid"] or obs["rf"]["value"]:
                        self.assertTrue(all(k == "permit" and not v
                                            for _, k, v in list(self.h.trace)[marker:]))

    def test_T15_reconnect(self):
        self.active()
        boot = self.c.boot_id
        self.c.disconnect()
        self.assertEqual(self.send(1, "heartbeat", boot_id=boot)["reason"], "REPLAY")
        self.send(2, "heartbeat", boot_id=self.c.boot_id)
        self.assertEqual(self.c.state, "FAULT")
        self.assertEqual(self.h.trace[-1][1:], ("permit", False))

    def test_T16_stuck(self):
        for rf, reason in ((True, "RF_STUCK"), (None, "RF_UNKNOWN")):
            self.setUp()
            self.stopping()
            self.step(30, rf=rf)
            self.step(1000)
            self.assertEqual(self.c.fault, reason)
            self.assertEqual(self.h.trace[-1][1:], ("permit", False))

    def test_T07_gap_hidden_by_refresh(self):
        self.active()
        old = self.h.samples.copy()
        self.h.clock.advance(51)
        for k, (_, raw, valid, unit, cal, sat, plausible) in old.items():
            self.h.inject(k, raw, valid=valid, unit=unit, calibration=cal,
                          saturated=sat, plausible=plausible)
        self.c.tick()
        self.assertEqual(self.c.fault, "STALE_OBSERVATION")
        self.assertEqual(self.h.trace[-1][1:], ("permit", False))

    def test_T03_protocol(self):
        def send(i, op, **args):
            reply = self.send(i, op, boot_id=self.c.boot_id, **args)
            self.assertTrue(reply["ok"], reply)
        send(1, "select", filter="F_LOW")
        send(2, "arm")
        self.step(4)
        self.step(filter="F_LOW", enabled=True, PWR=True, ready=True, F_LOW=True)
        self.step(6)
        send(3, "request", asserted=True)
        self.step(ptt=True, XMT=True)
        self.step(3)
        self.assertTrue(self.send(4, "status")["commanded"]["permit"])
        send(5, "request", asserted=False)
        send(3, "request", asserted=True)
        self.assertFalse(self.c.outputs["permit"])
        self.assertEqual(self.h.trace[-1][1:], ("permit", False))

    def test_T07_post_inhibit_evidence(self):
        for cause in ("disarm", "disconnect", "trip"):
            self.setUp()
            self.active()
            if cause == "trip":
                self.step(trip=True)
            elif cause == "disconnect":
                self.c.disconnect()
            else:
                self.cmd("disarm")
            self.step(4)
            self.assertEqual(self.h.trace[-1][1:], ("permit", False))
            self.step(rf=False)
            self.step(1)
            self.assertTrue(self.c.outputs["ptt"])
            self.step(1)
            self.assertFalse(self.c.outputs["ptt"])

    def test_T08_simultaneous_faults(self):
        for signal in (dict(trip=True), dict(interlock=False)):
            self.setUp()
            self.step(rf=None, **signal)
            self.idle()
            self.step(2)
            self.assertEqual(self.cmd("arm"), "FAULT_LATCHED")
            self.assertEqual(self.cmd("acknowledge"), "OK")

    def test_T10_exhaustion(self):
        self.active()
        self.assertEqual(self.send(10**479, "hello")["reason"], "BAD_FRAME")
        boot = self.c.boot_id
        self.assertEqual(self.send(2**32 - 1, "hello")["reason"], "ID_EXHAUSTED")
        self.assertNotEqual(boot, self.c.boot_id)
        self.assertFalse(self.c.outputs["permit"])
        self.assertEqual(self.send(1, "status")["state"], "FAULT")

    def test_T11_interrupted_feedback(self):
        self.requested()
        self.h.clock.advance(2)
        self.h.inject("ptt", False)
        self.p.handle(b'{}')
        self.step(1, ptt=True)
        self.assertFalse(self.c.outputs["permit"])
        self.step(3)
        self.assertTrue(self.c.outputs["permit"])
        self.setUp()
        self.prepare()
        self.h.clock.advance(3)
        self.h.inject("filter", "F_2")
        self.p.handle(b'{}')
        self.step(1, filter="NONE")
        self.assertEqual(self.c.outputs["filter"], "NONE")
        self.step(4)
        self.assertEqual(self.c.outputs["filter"], "F_LOW")
