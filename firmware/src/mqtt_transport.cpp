#include "mqtt_transport.h"

bool parseRiskLevel(const std::string& text, RiskLevel& out) {
    if (text == "NORMAL") { out = RISK_NORMAL; return true; }
    if (text == "WARNING") { out = RISK_WARNING; return true; }
    if (text == "ALERT") { out = RISK_ALERT; return true; }
    return false;
}

CommandValidationCode validateCommand(
    const CommandEnvelope& command,
    const std::string& expectedDevice,
    const std::string& expectedTrial,
    ArchMode mode,
    RiskLevel currentRisk,
    uint32_t lastAcceptedSeq
) {
    if (!command.parsed || command.cmd.empty() || command.deviceId.empty() || command.seq == 0) {
        return CMD_REJECT_MALFORMED;
    }
    if (command.deviceId != expectedDevice) {
        return CMD_REJECT_DEVICE;
    }
    if (!expectedTrial.empty() && command.trialId != expectedTrial) {
        return CMD_REJECT_TRIAL;
    }
    if (command.seq <= lastAcceptedSeq) {
        return CMD_REJECT_STALE;
    }

    const bool mitigationOff = command.cmd == "FAN_OFF" || command.cmd == "MITIGATION_OFF";
    if (mitigationOff && currentRisk == RISK_ALERT) {
        return CMD_REJECT_ACTIVE_ALERT;
    }
    if (mitigationOff) {
        return CMD_ACCEPT;
    }

    if (command.cmd == "SET_RISK_STATE") {
        if (mode != MODE_A1_CENTRALIZED) {
            return CMD_REJECT_MODE;
        }
        RiskLevel parsedTarget = RISK_NORMAL;
        if (!parseRiskLevel(command.targetState, parsedTarget)) {
            return CMD_REJECT_TARGET;
        }
        return CMD_ACCEPT;
    }

    return CMD_REJECT_MALFORMED;
}

const char* commandValidationReason(CommandValidationCode code) {
    switch (code) {
        case CMD_ACCEPT: return "ACCEPTED";
        case CMD_REJECT_MALFORMED: return "MALFORMED_COMMAND";
        case CMD_REJECT_STALE: return "STALE_SEQUENCE";
        case CMD_REJECT_DEVICE: return "WRONG_DEVICE";
        case CMD_REJECT_TRIAL: return "WRONG_TRIAL";
        case CMD_REJECT_MODE: return "WRONG_ARCH_MODE";
        case CMD_REJECT_ACTIVE_ALERT: return "ACTIVE_ALERT";
        case CMD_REJECT_TARGET: return "INVALID_TARGET_STATE";
        default: return "UNKNOWN";
    }
}
