#include <cassert>
#include "trial_fsm.h"

int main() {
    TrialFsm fsm;
    assert(fsm.state() == ST_BOOT);
    assert(!fsm.handle(EVT_STIMULUS));
    assert(fsm.handle(EVT_BOOT_COMPLETE));
    assert(fsm.state() == ST_WARMUP);
    assert(fsm.handle(EVT_WARMUP_DONE));
    assert(fsm.state() == ST_BASELINE_ACQUIRE);

    // No READY without verified baseline stability.
    assert(!fsm.handle(EVT_BASELINE_STABLE, false));
    assert(fsm.state() == ST_BASELINE_ACQUIRE);
    assert(fsm.handle(EVT_BASELINE_STABLE, true));
    assert(fsm.state() == ST_READY);

    assert(fsm.handle(EVT_STIMULUS));
    assert(fsm.state() == ST_TRIAL_ACTIVE);
    assert(fsm.handle(EVT_ALERT));
    assert(fsm.state() == ST_ALERT_ACTIVE);
    assert(!fsm.handle(EVT_WASHOUT_STABLE, true));
    assert(fsm.handle(EVT_TRIAL_COMPLETE));
    assert(fsm.state() == ST_WASHOUT);
    assert(!fsm.handle(EVT_WASHOUT_STABLE, false));
    assert(fsm.handle(EVT_WASHOUT_STABLE, true));
    assert(fsm.state() == ST_READY);

    assert(fsm.handle(EVT_FAULT));
    assert(fsm.state() == ST_FAULT);
    assert(!fsm.handle(EVT_STIMULUS));
    assert(fsm.handle(EVT_RESET));
    assert(fsm.state() == ST_BOOT);

    TrialFsmConfig cfg;
    assert(cfg.baselineWindowS > 0);
    assert(cfg.washoutK > 0.0f);
    return 0;
}
