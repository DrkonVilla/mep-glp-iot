#include <cassert>
#include <string>
#include "event_log.h"

int main() {
    TrialSummaryData s;
    s.deviceId = "esp32-01";
    s.trialId = "T001";
    s.mode = MODE_A2_EDGE;
    s.baselineMq2 = 800.0f;
    s.baselineMq5 = 900.0f;
    s.sdMq2 = 5.0f;
    s.sdMq5 = 6.0f;
    s.peakMq2 = 1300;
    s.peakMq5 = 1250;
    s.maxDeltaMq2 = 500.0f;
    s.maxDeltaMq5 = 350.0f;
    s.times.t_stimulus_us = 100;
    s.times.t_threshold_us = 200;
    s.times.t_decision_us = 210;
    s.times.t_actuation_gpio_us = 220;
    s.gpioMitigation = true;
    s.physicalMitigationAvailable = false;

    const std::string json = serializeTrialSummary(s);
    assert(json.find("\"event\":\"TRIAL_SUMMARY\"") != std::string::npos);
    assert(json.find("\"trial_id\":\"T001\"") != std::string::npos);
    assert(json.find("\"arch_mode\":\"A2_EDGE\"") != std::string::npos);
    assert(json.find("\"t_stimulus_us\":100") != std::string::npos);
    assert(json.find("\"I4_gpio_mitigation\":1") != std::string::npos);
    assert(json.find("\"I4_physical_mitigation\":\"NA\"") != std::string::npos);
    assert(json.find("ppm") == std::string::npos);

    const std::string ack = serializeAck("esp32-01", "T001", 7, "REJECTED", "ACTIVE_ALERT");
    assert(ack.find("\"event\":\"ACK\"") != std::string::npos);
    assert(ack.find("\"reason\":\"ACTIVE_ALERT\"") != std::string::npos);

    const std::string state = serializeTrialState("esp32-01", "T001", ST_READY, RISK_NORMAL);
    assert(state.find("\"event\":\"TRIAL_STATE\"") != std::string::npos);

    const std::string fault = serializeFault("esp32-01", "T001", "SENSOR_STUCK");
    assert(fault.find("\"event\":\"FAULT\"") != std::string::npos);
    return 0;
}
