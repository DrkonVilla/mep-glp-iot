#include <cassert>
#include "protocol.h"

int main() {
    assert(PIN_MQ2_ADC == 34);
    assert(PIN_MQ5_ADC == 35);
    assert(PIN_LED_GREEN == 25);
    assert(PIN_LED_RED == 23);
    assert(PIN_BUZZER == 19);
    assert(PIN_STIMULUS_SYNC == 27);
    assert(PIN_MITIGATION_FAN == 26);
    assert(PIN_ACTUATOR_FB == 32);

    assert(computeRiskFromDeltas(149.999f, 0.0f) == RISK_NORMAL);
    assert(computeRiskFromDeltas(150.0f, 0.0f) == RISK_WARNING);
    assert(computeRiskFromDeltas(399.999f, 0.0f) == RISK_WARNING);
    assert(computeRiskFromDeltas(400.0f, 0.0f) == RISK_ALERT);
    assert(computeRiskFromDeltas(0.0f, 400.0f) == RISK_ALERT);
    return 0;
}
