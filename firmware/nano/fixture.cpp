#include "fixture.hpp"

namespace fixture {
void Sequencer::tick(uint32_t now, const Sample& s, Command cmd) {
    if (!verified) {
        why = Reason::Unverified;
        return;
    }
    const bool gap = seen && (now - lastTick > limits.maxAge || now == lastTick ||
                              now - lastSample > limits.maxAge ||
                              s.at - lastSample > limits.maxAge ||
                              s.at == lastSample);
    lastSample = s.at;
    lastTick = now;
    seen = true;
    if (gap || !s.valid || now - s.at > limits.maxAge) {
        fail(now, Reason::Stale);
        return;
    }
    if (!s.isolated || !s.gateHealthy || !s.rfAbsent || !s.linkHealthy) {
        fail(now, Reason::Unsafe);
        return;
    }
    const bool active = phase == State::Closing || phase == State::Held;
    if (s.contacts && (s.contacts != selected || (!active && phase != State::Opening))) {
        fail(now, Reason::Mismatch);
        return;
    }
    const uint32_t elapsed = now - started;
    if (phase == State::Fault) {
        if (cmd.action == Action::Acknowledge && released && !s.held && !s.contacts) {
            enter(State::Disarmed, now);
            released = false;
        } else if (s.held || s.contacts || cmd.action != Action::None) {
            released = !s.held && !s.contacts && cmd.action == Action::Release;
        }
        return;
    }
    if (phase == State::Opening) {
        if (elapsed >= limits.travel) fail(now, Reason::Timeout);
        else if (settled(s.at, !s.contacts && now - s.at < elapsed)) enter(State::Disarmed, now, Reason::Stopped);
        return;
    }
    if (active && (elapsed >= limits.maxHold ||
                   (phase == State::Closing && elapsed >= limits.travel))) {
        fail(now, Reason::Timeout);
        return;
    }
    if (phase == State::Held && s.contacts != selected) {
        fail(now, Reason::Mismatch);
        return;
    }
    if (cmd.action == Action::Stop || cmd.action == Action::Release ||
        (active && !s.held)) {
        released = !active && cmd.action == Action::Release && !s.held;
        enter(active ? State::Opening : State::Disarmed, now, Reason::Stopped);
        return;
    }
    if (active) {
        if (cmd.action != Action::None) fail(now, Reason::Rejected);
        else if (phase == State::Closing && settled(s.at, s.contacts == selected && now - s.at < elapsed))
            phase = State::Held;  // Preserve original maxHold deadline.
        return;
    }
    if (phase == State::Disarmed) {
        if (cmd.action == Action::Arm && released && !s.held && cmd.channel < 8) {
            selected = static_cast<uint8_t>(1u << cmd.channel);
            released = false;
            enter(State::Break, now);
        } else if (s.held || cmd.action != Action::None) {
            released = false;
            why = Reason::Rejected;
        }
        return;
    }
    if (elapsed >= limits.armWindow) {
        fail(now, Reason::Timeout);
    } else if (phase == State::Ready && cmd.action == Action::Press && s.held &&
               now == s.at &&
               cmd.channel < 8 && (1u << cmd.channel) == selected) {
        enter(State::Closing, now);
    } else if (cmd.action != Action::None || s.held) {
        fail(now, Reason::Rejected);
    } else if (elapsed >= limits.breakTime && now - s.at <= elapsed - limits.breakTime) {
        phase = State::Ready;
    }
}
}  // namespace fixture
