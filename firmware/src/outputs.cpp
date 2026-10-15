#include "outputs.h"

OutputState outputPolicy(RiskLevel level, bool warningBlinkPhase) {
    switch (level) {
        case RISK_ALERT:
            return {false, true, true, true};
        case RISK_WARNING:
            return {false, warningBlinkPhase, false, false};
        case RISK_NORMAL:
        default:
            return {true, false, false, false};
    }
}
