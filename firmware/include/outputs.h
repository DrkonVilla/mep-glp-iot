#pragma once

#include "protocol.h"

struct OutputState {
    bool green;
    bool red;
    bool buzzer;
    bool mitigation;
};

OutputState outputPolicy(RiskLevel level, bool warningBlinkPhase);
