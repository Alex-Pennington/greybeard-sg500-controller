#pragma once
#include <stdint.h>

// Disconnected contact fixture only. No PA, filter or transmitter semantics.
namespace fixture {
enum class Action : uint8_t { None, Arm, Press, Release, Stop, Acknowledge };
enum class State : uint8_t { Disarmed, Break, Ready, Closing, Held, Opening, Fault };
enum class Reason : uint8_t {
    Reset, Unverified, Idle, Rejected, Unsafe, Stale, Mismatch, Timeout, Stopped
};

struct Limits {
    uint16_t maxAge, breakTime, travel, settle, maxHold, armWindow;
    bool valid() const {
        return maxAge && breakTime && settle && travel > settle &&
               travel - settle >= 2 && maxHold > travel &&
               armWindow > breakTime && armWindow - breakTime >= 2;
    }
};

struct Sample {
    uint32_t at;
    uint8_t contacts;  // Independent normally-open contact bitmap, all eight.
    bool valid, isolated, gateHealthy, rfAbsent, linkHealthy, held;
};

struct Command {
    Action action;
    uint8_t channel;  // Opaque fixture index 0..7, never a GPIO number.
};

class Sequencer {
    const Limits limits;
    const bool verified;
    uint32_t started = 0, stableSince = 0;
    uint32_t lastSample = 0, lastTick = 0;
    bool tracking = false, seen = false, released = false;
    uint8_t selected = 0;
    State phase = State::Disarmed;
    Reason why = Reason::Reset;

    void enter(State next, uint32_t now, Reason reason = Reason::Idle) {
        phase = next;
        started = now;
        tracking = false;
        why = reason;
    }

    void fail(uint32_t now, Reason reason) {
        if (phase != State::Fault) enter(State::Fault, now, reason);
        released = false;
    }

    bool settled(uint32_t now, bool match) {
        if (!match) tracking = false;
        else if (!tracking) {
            tracking = true;
            stableSince = now;
        }
        return tracking && now - stableSince >= limits.settle;
    }

public:
    Sequencer(Limits configuration, bool approved)
        : limits(configuration), verified(approved && configuration.valid()) {}

    State state() const { return phase; }
    Reason reason() const { return why; }
    uint8_t demand() const {
        return verified && (phase == State::Closing || phase == State::Held)
            ? selected : 0;
    }

    void tick(uint32_t now, const Sample& s, Command cmd);
};
}  // namespace fixture
