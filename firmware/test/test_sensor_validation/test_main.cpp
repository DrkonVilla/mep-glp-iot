#include <cassert>
#include "sensor_validation.h"

int main() {
    SensorFaultDetector detector;
    assert(detector.update(1200, 1300) == SENSOR_FAULT_NONE);
    assert(detector.update(0, 1300) == SENSOR_FAULT_ZERO);
    detector.reset();
    assert(detector.update(1200, 4095) == SENSOR_FAULT_SATURATION);

    detector.reset();
    for (int i = 0; i < 7; ++i) {
        assert(detector.update(1234, 1500 + i) == SENSOR_FAULT_NONE);
    }
    assert(detector.update(1234, 1600) == SENSOR_FAULT_STUCK);

    detector.reset();
    for (int i = 0; i < 20; ++i) {
        assert(detector.update(1200 + (i % 3), 1300 + (i % 5)) == SENSOR_FAULT_NONE);
    }
    return 0;
}
