#include "protocol.h"

#include <algorithm>

RiskLevel computeRiskFromDeltas(float deltaMq2, float deltaMq5) {
    const float maxDelta = std::max(deltaMq2, deltaMq5);
    if (maxDelta >= TH_ALERT_DELTA) {
        return RISK_ALERT;
    }
    if (maxDelta >= TH_WARNING_DELTA) {
        return RISK_WARNING;
    }
    return RISK_NORMAL;
}
