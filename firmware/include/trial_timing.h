#pragma once

#include <cstdint>

struct TrialTimestamps {
    int64_t t_stimulus_us = 0;
    int64_t t_threshold_us = 0;
    int64_t t_decision_us = 0;
    int64_t t_actuation_gpio_us = 0;
    int64_t t_actuator_fb_us = 0;

    bool recordStimulus(int64_t nowUs);
    bool recordThreshold(int64_t nowUs);
    bool recordDecision(int64_t nowUs);
    bool recordActuation(int64_t nowUs);
    bool recordActuatorFeedback(int64_t nowUs);
    void reset();
};
