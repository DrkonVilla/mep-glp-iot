#pragma once

#include <cstdint>

constexpr int PIN_MQ2_ADC = 34;
constexpr int PIN_MQ5_ADC = 35;
constexpr int PIN_LED_GREEN = 25;
constexpr int PIN_LED_RED = 23;
constexpr int PIN_BUZZER = 19;
constexpr int PIN_STIMULUS_SYNC = 27;
constexpr int PIN_MITIGATION_FAN = 26;
constexpr int PIN_ACTUATOR_FB = 32;

constexpr float TH_WARNING_DELTA = 150.0f;
constexpr float TH_ALERT_DELTA = 400.0f;

enum ArchMode : uint8_t {
    MODE_A1_CENTRALIZED = 0,
    MODE_A2_EDGE = 1,
};

enum FsmState : uint8_t {
    ST_BOOT = 0,
    ST_WARMUP,
    ST_BASELINE_ACQUIRE,
    ST_READY,
    ST_TRIAL_ACTIVE,
    ST_ALERT_ACTIVE,
    ST_WASHOUT,
    ST_FAULT,
};

enum RiskLevel : uint8_t {
    RISK_NORMAL = 0,
    RISK_WARNING = 1,
    RISK_ALERT = 2,
};

RiskLevel computeRiskFromDeltas(float deltaMq2, float deltaMq5);
