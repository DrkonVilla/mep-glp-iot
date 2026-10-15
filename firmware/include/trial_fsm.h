#pragma once

#include "protocol.h"

enum FsmEvent : unsigned char {
    EVT_BOOT_COMPLETE = 0,
    EVT_WARMUP_DONE,
    EVT_BASELINE_STABLE,
    EVT_STIMULUS,
    EVT_ALERT,
    EVT_TRIAL_COMPLETE,
    EVT_WASHOUT_STABLE,
    EVT_FAULT,
    EVT_RESET,
};

struct TrialFsmConfig {
    unsigned baselineWindowS = 30;  // provisional until pilot
    float washoutK = 2.0f;          // provisional until pilot

    TrialFsmConfig() = default;

    TrialFsmConfig(unsigned windowS, float k)
        : baselineWindowS(windowS),
          washoutK(k) {}
};

class TrialFsm {
public:
    explicit TrialFsm(TrialFsmConfig cfg = {});
    bool handle(FsmEvent event, bool conditionVerified = true);
    FsmState state() const { return state_; }
    const TrialFsmConfig& config() const { return config_; }

private:
    FsmState state_ = ST_BOOT;
    TrialFsmConfig config_{};
};
