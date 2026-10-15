#include "trial_timing.h"

namespace {
bool setOnce(int64_t& target, int64_t nowUs) {
    if (target != 0 || nowUs <= 0) {
        return false;
    }
    target = nowUs;
    return true;
}
}

bool TrialTimestamps::recordStimulus(int64_t nowUs) { return setOnce(t_stimulus_us, nowUs); }
bool TrialTimestamps::recordThreshold(int64_t nowUs) { return setOnce(t_threshold_us, nowUs); }
bool TrialTimestamps::recordDecision(int64_t nowUs) { return setOnce(t_decision_us, nowUs); }
bool TrialTimestamps::recordActuation(int64_t nowUs) { return setOnce(t_actuation_gpio_us, nowUs); }
bool TrialTimestamps::recordActuatorFeedback(int64_t nowUs) { return setOnce(t_actuator_fb_us, nowUs); }

void TrialTimestamps::reset() {
    t_stimulus_us = 0;
    t_threshold_us = 0;
    t_decision_us = 0;
    t_actuation_gpio_us = 0;
    t_actuator_fb_us = 0;
}
