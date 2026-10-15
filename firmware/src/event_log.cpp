#include "event_log.h"

#include <iomanip>
#include <sstream>

namespace {
std::string escaped(const std::string& value) {
    std::ostringstream out;
    for (char c : value) {
        switch (c) {
            case '\\': out << "\\\\"; break;
            case '"': out << "\\\""; break;
            case '\n': out << "\\n"; break;
            case '\r': out << "\\r"; break;
            case '\t': out << "\\t"; break;
            default: out << c; break;
        }
    }
    return out.str();
}

const char* archName(ArchMode mode) {
    return mode == MODE_A1_CENTRALIZED ? "A1_CENTRALIZED" : "A2_EDGE";
}

const char* riskName(RiskLevel level) {
    switch (level) {
        case RISK_WARNING: return "WARNING";
        case RISK_ALERT: return "ALERT";
        case RISK_NORMAL:
        default: return "NORMAL";
    }
}

const char* stateName(FsmState state) {
    switch (state) {
        case ST_BOOT: return "BOOT";
        case ST_WARMUP: return "WARMUP";
        case ST_BASELINE_ACQUIRE: return "BASELINE_ACQUIRE";
        case ST_READY: return "READY";
        case ST_TRIAL_ACTIVE: return "TRIAL_ACTIVE";
        case ST_ALERT_ACTIVE: return "ALERT_ACTIVE";
        case ST_WASHOUT: return "WASHOUT";
        case ST_FAULT: return "FAULT";
        default: return "UNKNOWN";
    }
}

void addFloat(std::ostringstream& out, const char* name, float value) {
    out << ",\"" << name << "\":" << std::fixed << std::setprecision(3) << value;
}
}

std::string serializeTrialSummary(const TrialSummaryData& data) {
    std::ostringstream out;
    out << "{\"event\":\"TRIAL_SUMMARY\""
        << ",\"device_id\":\"" << escaped(data.deviceId) << "\""
        << ",\"trial_id\":\"" << escaped(data.trialId) << "\""
        << ",\"arch_mode\":\"" << archName(data.mode) << "\"";
    addFloat(out, "mq2_baseline", data.baselineMq2);
    addFloat(out, "mq5_baseline", data.baselineMq5);
    addFloat(out, "baseline_sd_mq2", data.sdMq2);
    addFloat(out, "baseline_sd_mq5", data.sdMq5);
    out << ",\"mq2_peak_raw\":" << data.peakMq2
        << ",\"mq5_peak_raw\":" << data.peakMq5;
    addFloat(out, "mq2_max_delta", data.maxDeltaMq2);
    addFloat(out, "mq5_max_delta", data.maxDeltaMq5);
    out << ",\"t_stimulus_us\":" << data.times.t_stimulus_us
        << ",\"t_threshold_us\":" << data.times.t_threshold_us
        << ",\"t_decision_us\":" << data.times.t_decision_us
        << ",\"t_actuation_gpio_us\":" << data.times.t_actuation_gpio_us
        << ",\"t_actuator_feedback_us\":" << data.times.t_actuator_fb_us
        << ",\"I4_gpio_mitigation\":" << (data.gpioMitigation ? 1 : 0)
        << ",\"I4_physical_mitigation\":";
    if (data.physicalMitigationAvailable) {
        out << (data.physicalMitigation ? 1 : 0);
    } else {
        out << "\"NA\"";
    }
    out << "}";
    return out.str();
}

std::string serializeAck(
    const std::string& deviceId,
    const std::string& trialId,
    uint32_t seq,
    const std::string& status,
    const std::string& reason
) {
    std::ostringstream out;
    out << "{\"event\":\"ACK\""
        << ",\"device_id\":\"" << escaped(deviceId) << "\""
        << ",\"trial_id\":\"" << escaped(trialId) << "\""
        << ",\"seq\":" << seq
        << ",\"status\":\"" << escaped(status) << "\""
        << ",\"reason\":\"" << escaped(reason) << "\"}"
        ;
    return out.str();
}

std::string serializeTrialState(
    const std::string& deviceId,
    const std::string& trialId,
    FsmState fsmState,
    RiskLevel riskLevel
) {
    std::ostringstream out;
    out << "{\"event\":\"TRIAL_STATE\""
        << ",\"device_id\":\"" << escaped(deviceId) << "\""
        << ",\"trial_id\":\"" << escaped(trialId) << "\""
        << ",\"fsm_state\":\"" << stateName(fsmState) << "\""
        << ",\"risk_level\":\"" << riskName(riskLevel) << "\"}"
        ;
    return out.str();
}

std::string serializeFault(
    const std::string& deviceId,
    const std::string& trialId,
    const std::string& code
) {
    std::ostringstream out;
    out << "{\"event\":\"FAULT\""
        << ",\"device_id\":\"" << escaped(deviceId) << "\""
        << ",\"trial_id\":\"" << escaped(trialId) << "\""
        << ",\"code\":\"" << escaped(code) << "\"}"
        ;
    return out.str();
}
