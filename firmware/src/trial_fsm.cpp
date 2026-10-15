#include "trial_fsm.h"

TrialFsm::TrialFsm(TrialFsmConfig cfg) : config_(cfg) {}

bool TrialFsm::handle(FsmEvent event, bool conditionVerified) {
    if (event == EVT_FAULT && state_ != ST_FAULT) {
        state_ = ST_FAULT;
        return true;
    }
    if (state_ == ST_FAULT) {
        if (event == EVT_RESET) {
            state_ = ST_BOOT;
            return true;
        }
        return false;
    }

    switch (state_) {
        case ST_BOOT:
            if (event == EVT_BOOT_COMPLETE) { state_ = ST_WARMUP; return true; }
            return false;
        case ST_WARMUP:
            if (event == EVT_WARMUP_DONE) { state_ = ST_BASELINE_ACQUIRE; return true; }
            return false;
        case ST_BASELINE_ACQUIRE:
            if (event == EVT_BASELINE_STABLE && conditionVerified) { state_ = ST_READY; return true; }
            return false;
        case ST_READY:
            if (event == EVT_STIMULUS) { state_ = ST_TRIAL_ACTIVE; return true; }
            return false;
        case ST_TRIAL_ACTIVE:
            if (event == EVT_ALERT) { state_ = ST_ALERT_ACTIVE; return true; }
            if (event == EVT_TRIAL_COMPLETE) { state_ = ST_WASHOUT; return true; }
            return false;
        case ST_ALERT_ACTIVE:
            if (event == EVT_TRIAL_COMPLETE) { state_ = ST_WASHOUT; return true; }
            return false;
        case ST_WASHOUT:
            if (event == EVT_WASHOUT_STABLE && conditionVerified) { state_ = ST_READY; return true; }
            return false;
        case ST_FAULT:
        default:
            return false;
    }
}
