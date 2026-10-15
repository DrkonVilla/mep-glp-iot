#pragma once

#include <cstdint>

constexpr uint8_t PREPILOT_STUCK_SAMPLES = 8;

enum SensorFaultCode : uint8_t {
    SENSOR_FAULT_NONE = 0,
    SENSOR_FAULT_ZERO,
    SENSOR_FAULT_SATURATION,
    SENSOR_FAULT_STUCK,
};

class SensorFaultDetector {
public:
    SensorFaultCode update(int rawMq2, int rawMq5);
    void reset();

private:
    int lastMq2_ = -1;
    int lastMq5_ = -1;
    uint8_t sameMq2_ = 0;
    uint8_t sameMq5_ = 0;
};

const char* sensorFaultName(SensorFaultCode code);
