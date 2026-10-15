#include "control_policy.h"

bool parseArchModeText(const std::string& text, ArchMode& out) {
    if (text == "A1_CENTRALIZED" || text == "A1") {
        out = MODE_A1_CENTRALIZED;
        return true;
    }
    if (text == "A2_EDGE" || text == "A2") {
        out = MODE_A2_EDGE;
        return true;
    }
    return false;
}

bool canConfigureTrial(FsmState state) {
    return state == ST_READY;
}

bool canEndTrial(FsmState state) {
    return state == ST_TRIAL_ACTIVE || state == ST_ALERT_ACTIVE;
}

bool canAcceptStimulus(FsmState state) {
    return state == ST_READY;
}
