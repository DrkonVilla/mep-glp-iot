#include <cassert>
#include "trial_timing.h"
#include "outputs.h"

int main() {
    TrialTimestamps t;
    assert(t.recordStimulus(100));
    assert(!t.recordStimulus(200));
    assert(t.t_stimulus_us == 100);
    assert(t.recordThreshold(300));
    assert(!t.recordThreshold(350));
    assert(t.t_threshold_us == 300);
    assert(t.recordDecision(400));
    assert(t.recordActuation(500));
    assert(t.t_decision_us == 400);
    assert(t.t_actuation_gpio_us == 500);

    auto normal = outputPolicy(RISK_NORMAL, true);
    assert(normal.green && !normal.red && !normal.buzzer && !normal.mitigation);
    auto warningOff = outputPolicy(RISK_WARNING, false);
    assert(!warningOff.green && !warningOff.red && !warningOff.buzzer && !warningOff.mitigation);
    auto warningOn = outputPolicy(RISK_WARNING, true);
    assert(!warningOn.green && warningOn.red && !warningOn.buzzer && !warningOn.mitigation);
    auto alert = outputPolicy(RISK_ALERT, false);
    assert(!alert.green && alert.red && alert.buzzer && alert.mitigation);

    t.reset();
    assert(t.t_stimulus_us == 0 && t.t_actuation_gpio_us == 0);
    return 0;
}
