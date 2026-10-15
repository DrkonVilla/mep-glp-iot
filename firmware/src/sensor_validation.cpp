#include "sensor_validation.h"

namespace {
uint8_t nextRun(int current, int previous, uint8_t run) {
    if (current == previous) {
        return run < 255 ? static_cast<uint8_t>(run + 1) : run;
    }
    return 1;
}
}

SensorFaultCode SensorFaultDetector::update(int rawMq2, int rawMq5) {
    if (rawMq2 <= 0 || rawMq5 <= 0) {
        lastMq2_ = rawMq2;
        lastMq5_ = rawMq5;
        return SENSOR_FAULT_ZERO;
    }
    if (rawMq2 >= 4095 || rawMq5 >= 4095) {
        lastMq2_ = rawMq2;
        lastMq5_ = rawMq5;
        return SENSOR_FAULT_SATURATION;
    }

    sameMq2_ = nextRun(rawMq2, lastMq2_, sameMq2_);
    sameMq5_ = nextRun(rawMq5, lastMq5_, sameMq5_);
    lastMq2_ = rawMq2;
    lastMq5_ = rawMq5;
    if (sameMq2_ >= PREPILOT_STUCK_SAMPLES || sameMq5_ >= PREPILOT_STUCK_SAMPLES) {
        return SENSOR_FAULT_STUCK;
    }
    return SENSOR_FAULT_NONE;
}

void SensorFaultDetector::reset() {
    lastMq2_ = -1;
    lastMq5_ = -1;
    sameMq2_ = 0;
    sameMq5_ = 0;
}

const char* sensorFaultName(SensorFaultCode code) {
    switch (code) {
        case SENSOR_FAULT_ZERO: return "SENSOR_ZERO";
        case SENSOR_FAULT_SATURATION: return "SENSOR_SATURATION";
        case SENSOR_FAULT_STUCK: return "SENSOR_STUCK";
        case SENSOR_FAULT_NONE:
        default: return "NONE";
    }
}
