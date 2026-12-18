#include <initializer_list>
#include "nano/fixture.hpp"
#include <assert.h>
#include <stdio.h>

using namespace fixture;
constexpr Limits synthetic{5, 3, 6, 2, 10, 12};
struct Rig {
    Sequencer core{synthetic, true};
    uint32_t t = UINT32_MAX - 4;
    uint8_t channel = 0;
    Sample s{0, 0, true, true, true, true, true, false};
    void step(Action a = Action::None, uint32_t dt = 1, uint32_t age = 0) {
        t += dt;
        s.at = t - age;
        core.tick(t, s, {a, channel});
        const uint8_t d = core.demand();
        assert(!d || (s.held && s.valid && s.isolated && s.rfAbsent &&
                       s.linkHealthy && s.gateHealthy && d == (1u << channel)));
    }
    void ready() {
        step(Action::Release);
        step(Action::Arm);
        step(Action::None, 2);
        assert(core.state() == State::Break);
        step();  // crosses timer wrap
        assert(core.state() == State::Ready && !core.demand());
    }
    void press() {
        ready();
        s.held = true;
        step(Action::Press);
        assert(core.state() == State::Closing && core.demand());
    }
    void close() {
        press();
        s.contacts = 1u << channel;
        step();
        step();
        assert(core.state() == State::Closing);
        step();
        assert(core.state() == State::Held);
    }
    void fault(Reason reason) {
        assert(core.state() == State::Fault && core.reason() == reason && !core.demand());
    }
};

int main() {
    for (unsigned i = 0; i < 256; ++i) {
        Rig r;
        r.channel = i;
        if (i >= 8) {
            r.step(Action::Release);
            r.step(Action::Arm);
            assert(r.core.state() == State::Disarmed && !r.core.demand());
            continue;
        }
        r.close();
        r.step(Action::Stop);
        assert(!r.core.demand() && r.core.state() == State::Opening);
        r.s.contacts = 0;
        r.step();
        r.step(Action::None, 2);
        assert(r.core.state() == State::Disarmed);
        r.step(Action::Arm);
        assert(r.core.state() == State::Disarmed);
    }
    for (int i = 0; i < 2; ++i) {
        Sequencer locked(i ? synthetic : Limits{}, !i);
        for (unsigned a = 0; a < 256; ++a) {
            locked.tick(a, {a, 0, true, true, true, true, true, a == 2},
                        {static_cast<Action>(a), 0});
            assert(!locked.demand() && locked.state() == State::Disarmed &&
                   locked.reason() == Reason::Unverified);
        }
    }
    for (auto flag : {&Sample::isolated, &Sample::rfAbsent, &Sample::gateHealthy,
                      &Sample::valid, &Sample::linkHealthy}) {
        Rig r;
        r.close();
        r.s.*flag = false;
        r.step();
        r.fault(flag == &Sample::valid ? Reason::Stale : Reason::Unsafe);
        r.s.*flag = true;
        r.s.contacts = 0;
        r.step(Action::Acknowledge);
        assert(r.core.state() == State::Fault);
        r.s.held = false;
        r.step(Action::Release);
        r.step();
        r.step(Action::Acknowledge);
        assert(r.core.state() == State::Disarmed && !r.core.demand());
    }
    Rig wrong;
    wrong.press();
    wrong.s.contacts = 3;
    wrong.step();
    wrong.fault(Reason::Mismatch);
    Rig welded;
    welded.close();
    welded.step(Action::Release);
    welded.step(Action::None, 5);
    welded.step();
    welded.fault(Reason::Timeout);
    Rig bounce;
    bounce.press();
    for (int i = 0; i < 6; ++i) {
        bounce.s.contacts = i % 2;
        bounce.step();
    }
    bounce.fault(Reason::Timeout);
    Rig hold;
    hold.close();
    hold.step(Action::None, 5);
    hold.step(Action::None, 2);
    hold.fault(Reason::Timeout);
    Rig repeat;
    repeat.press();
    repeat.step(Action::None, 1, 1);
    repeat.fault(Reason::Stale);
    Rig gap;
    gap.press();
    gap.step(Action::None, 6);
    gap.fault(Reason::Stale);
    Rig delayed;
    delayed.press();
    delayed.s.contacts = 1;
    delayed.step(Action::None, 2, 1);
    delayed.step(Action::None, 2, 1);
    delayed.step(Action::None, 5, 1);
    delayed.fault(Reason::Stale);
    Limits shortTravel = synthetic;
    shortTravel.travel = shortTravel.settle + 1;
    assert(!shortTravel.valid());
    Limits shortWindow = synthetic;
    shortWindow.armWindow = shortWindow.breakTime + 1;
    assert(!shortWindow.valid());
    Rig early;
    early.step(Action::Release);
    early.step(Action::Arm);
    early.s.held = true;
    early.step(Action::Press);
    early.fault(Reason::Rejected);
    Rig expired;
    expired.ready();
    expired.step(Action::None, 5);
    expired.step(Action::None, 4);
    expired.fault(Reason::Timeout);
    Rig changed;
    changed.ready();
    changed.channel = 1;
    changed.s.held = true;
    changed.step(Action::Press);
    changed.fault(Reason::Rejected);
    puts("Fixture checks passed");
}
