#if !defined(__AVR_ATmega328P__) || F_CPU != 16000000UL
#error "M2 compile target is the classic 16 MHz ATmega328P Nano only"
#endif
#include <avr/interrupt.h>
#include <avr/wdt.h>
#include <util/atomic.h>
#include "fixture.hpp"

using namespace fixture;

// Bootloaders can change MCUSR before application entry. Zero means unknown.
volatile uint8_t resetFlags __attribute__((section(".noinit")));
extern "C" void captureReset() __attribute__((naked, used, section(".init3")));
void captureReset() {
    resetFlags = MCUSR;
    MCUSR = 0;
    wdt_disable();
}

static volatile uint32_t milliseconds;
ISR(TIMER1_COMPA_vect) { ++milliseconds; }

struct Diagnostics {
    uint32_t at;
    State state;
    Reason reason;
    uint8_t requestedMask;
    bool blocked;
};
volatile Diagnostics diagnostics;

// No output driver, pin table, transport or run-time override in this image.
struct DisabledBoard {
    static Sample read() { return {}; }
    static Command command() { return {}; }
    static void observe(uint32_t now, const Sequencer& core) {
        diagnostics.at = now;
        diagnostics.state = core.state();
        diagnostics.reason = core.reason();
        diagnostics.requestedMask = core.demand();
        diagnostics.blocked = true;
    }
};

int main() {
    Sequencer core(Limits{}, false);
    wdt_enable(WDTO_1S);
    TCCR1A = 0;  // Timer compare outputs disconnected.
    TCCR1B = 0;
    TCNT1 = 0;
    OCR1A = F_CPU / 64UL / 1000UL - 1;
    TIFR1 = _BV(OCF1A);
    TIMSK1 = _BV(OCIE1A);
    TCCR1B = _BV(WGM12) | _BV(CS11) | _BV(CS10);
    sei();
    uint32_t previous = UINT32_MAX;
    for (;;) {
        uint32_t now;
        ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { now = milliseconds; }
        if (now == previous) continue;
        previous = now;
        core.tick(now, DisabledBoard::read(), DisabledBoard::command());
        DisabledBoard::observe(now, core);
        wdt_reset();  // Only after a complete pass with clock progress.
    }
}
