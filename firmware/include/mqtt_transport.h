#pragma once

#include <cstdint>
#include <string>

#include "protocol.h"

struct CommandEnvelope {
    bool parsed = false;
    std::string cmd;
    std::string deviceId;
    std::string trialId;
    std::string targetState;
    uint32_t seq = 0;
};

enum CommandValidationCode : uint8_t {
    CMD_ACCEPT = 0,
    CMD_REJECT_MALFORMED,
    CMD_REJECT_STALE,
    CMD_REJECT_DEVICE,
    CMD_REJECT_TRIAL,
    CMD_REJECT_MODE,
    CMD_REJECT_ACTIVE_ALERT,
    CMD_REJECT_TARGET,
};

bool parseRiskLevel(const std::string& text, RiskLevel& out);
CommandValidationCode validateCommand(
    const CommandEnvelope& command,
    const std::string& expectedDevice,
    const std::string& expectedTrial,
    ArchMode mode,
    RiskLevel currentRisk,
    uint32_t lastAcceptedSeq
);

const char* commandValidationReason(CommandValidationCode code);
