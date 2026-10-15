#include <cassert>
#include "mqtt_transport.h"

int main() {
    CommandEnvelope valid;
    valid.parsed = true;
    valid.cmd = "SET_RISK_STATE";
    valid.deviceId = "esp32-01";
    valid.trialId = "T001";
    valid.targetState = "ALERT";
    valid.seq = 5;

    assert(validateCommand(valid, "esp32-01", "T001", MODE_A1_CENTRALIZED, RISK_NORMAL, 4) == CMD_ACCEPT);
    assert(validateCommand(valid, "esp32-01", "T001", MODE_A2_EDGE, RISK_NORMAL, 4) == CMD_REJECT_MODE);

    auto stale = valid;
    stale.seq = 4;
    assert(validateCommand(stale, "esp32-01", "T001", MODE_A1_CENTRALIZED, RISK_NORMAL, 4) == CMD_REJECT_STALE);

    auto wrongDevice = valid;
    wrongDevice.deviceId = "esp32-99";
    assert(validateCommand(wrongDevice, "esp32-01", "T001", MODE_A1_CENTRALIZED, RISK_NORMAL, 4) == CMD_REJECT_DEVICE);

    auto wrongTrial = valid;
    wrongTrial.trialId = "T999";
    assert(validateCommand(wrongTrial, "esp32-01", "T001", MODE_A1_CENTRALIZED, RISK_NORMAL, 4) == CMD_REJECT_TRIAL);

    auto malformed = valid;
    malformed.parsed = false;
    assert(validateCommand(malformed, "esp32-01", "T001", MODE_A1_CENTRALIZED, RISK_NORMAL, 4) == CMD_REJECT_MALFORMED);

    CommandEnvelope unsafeOff;
    unsafeOff.parsed = true;
    unsafeOff.cmd = "FAN_OFF";
    unsafeOff.deviceId = "esp32-01";
    unsafeOff.trialId = "T001";
    unsafeOff.seq = 6;
    assert(validateCommand(unsafeOff, "esp32-01", "T001", MODE_A1_CENTRALIZED, RISK_ALERT, 5) == CMD_REJECT_ACTIVE_ALERT);
    assert(validateCommand(unsafeOff, "esp32-01", "T001", MODE_A2_EDGE, RISK_ALERT, 5) == CMD_REJECT_ACTIVE_ALERT);

    RiskLevel target = RISK_NORMAL;
    assert(parseRiskLevel("ALERT", target) && target == RISK_ALERT);
    assert(!parseRiskLevel("INVALID", target));
    return 0;
}
