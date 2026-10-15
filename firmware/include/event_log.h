#pragma once

#include <cstdint>
#include <string>

#include "protocol.h"
#include "trial_timing.h"

struct TrialSummaryData {
    std::string deviceId;
    std::string trialId;
    ArchMode mode = MODE_A2_EDGE;
    float baselineMq2 = 0.0f;
    float baselineMq5 = 0.0f;
    float sdMq2 = 0.0f;
    float sdMq5 = 0.0f;
    int peakMq2 = 0;
    int peakMq5 = 0;
    float maxDeltaMq2 = 0.0f;
    float maxDeltaMq5 = 0.0f;
    TrialTimestamps times{};
    bool gpioMitigation = false;
    bool physicalMitigationAvailable = false;
    bool physicalMitigation = false;
};

std::string serializeTrialSummary(const TrialSummaryData& data);
std::string serializeAck(
    const std::string& deviceId,
    const std::string& trialId,
    uint32_t seq,
    const std::string& status,
    const std::string& reason
);
std::string serializeTrialState(
    const std::string& deviceId,
    const std::string& trialId,
    FsmState fsmState,
    RiskLevel riskLevel
);
std::string serializeFault(
    const std::string& deviceId,
    const std::string& trialId,
    const std::string& code
);
