#include <cassert>
#include "control_policy.h"

int main() {
    ArchMode mode = MODE_A2_EDGE;
    assert(parseArchModeText("A1_CENTRALIZED", mode) && mode == MODE_A1_CENTRALIZED);
    assert(parseArchModeText("A2", mode) && mode == MODE_A2_EDGE);
    assert(!parseArchModeText("BOGUS", mode));

    assert(canConfigureTrial(ST_READY));
    assert(!canConfigureTrial(ST_WARMUP));
    assert(!canConfigureTrial(ST_TRIAL_ACTIVE));

    assert(canEndTrial(ST_TRIAL_ACTIVE));
    assert(canEndTrial(ST_ALERT_ACTIVE));
    assert(!canEndTrial(ST_READY));
    assert(!canEndTrial(ST_WASHOUT));

    assert(canAcceptStimulus(ST_READY));
    assert(!canAcceptStimulus(ST_WARMUP));
    assert(!canAcceptStimulus(ST_WASHOUT));
    return 0;
}
