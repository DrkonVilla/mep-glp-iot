#include <Arduino.h>
#include <WiFi.h>
#include <MQTT.h>
#include <ArduinoJson.h>
#include <cmath>
#include <cstring>
#include "esp_timer.h"

#include "protocol.h"
#include "trial_timing.h"
#include "trial_fsm.h"
#include "outputs.h"
#include "mqtt_transport.h"
#include "event_log.h"
#include "control_policy.h"
#include "sensor_validation.h"

#if __has_include("mep_config_local.h")
#include "mep_config_local.h"
#endif

#ifndef MEP_WIFI_SSID
#define MEP_WIFI_SSID "CHANGE_ME"
#endif
#ifndef MEP_WIFI_PASSWORD
#define MEP_WIFI_PASSWORD "CHANGE_ME"
#endif
#ifndef MEP_MQTT_HOST
#define MEP_MQTT_HOST "CHANGE_ME_HOST"
#endif
#ifndef MEP_DEVICE_ID
#define MEP_DEVICE_ID "esp32-01"
#endif

constexpr uint16_t MQTT_PORT = 1883;  // physical node always enters through impairment proxy
constexpr BaseType_t SENSOR_CORE = 1;
constexpr BaseType_t COMM_CORE = 0;
constexpr uint32_t SENSOR_PERIOD_MS = 100;
constexpr uint32_t PROVISIONAL_WARMUP_MS = 5000;
constexpr size_t BASELINE_SAMPLES = 50;
constexpr float PROVISIONAL_WASHOUT_K = 2.0f;

struct TelemetryFrame {
    uint32_t seq;
    char trialId[24];
    ArchMode mode;
    int rawMq2;
    int rawMq5;
    float baselineMq2;
    float baselineMq5;
    float deltaMq2;
    float deltaMq5;
};

struct RiskCommandFrame {
    uint32_t seq;
    RiskLevel target;
};

struct AckFrame {
    char json[256];
};

WiFiClient wifiClient;
MQTTClient mqttClient(512);
QueueHandle_t telemetryQueue = nullptr;
QueueHandle_t riskCommandQueue = nullptr;
QueueHandle_t ackQueue = nullptr;

portMUX_TYPE stateMux = portMUX_INITIALIZER_UNLOCKED;
volatile bool gStimulusPending = false;
volatile int64_t gStimulusIsrUs = 0;
volatile float gInjectDeltaMq2 = 0.0f;
volatile float gInjectDeltaMq5 = 0.0f;
volatile bool gEndTrialPending = false;
volatile ArchMode gArchMode = MODE_A2_EDGE;
volatile RiskLevel gRiskLevel = RISK_NORMAL;

TrialFsm gFsm({30, PROVISIONAL_WASHOUT_K});
TrialTimestamps gTimes;
float gBaselineMq2 = 0.0f;
float gBaselineMq5 = 0.0f;
float gSdMq2 = 1.0f;
float gSdMq5 = 1.0f;
char gTrialId[24] = "T000";
char gWifiSsid[64] = MEP_WIFI_SSID;
char gWifiPass[64] = MEP_WIFI_PASSWORD;
char gMqttHost[64] = MEP_MQTT_HOST;
volatile bool gWifiReconfigPending = false;
uint32_t gTelemetrySeq = 0;
uint32_t gLastAcceptedCommandSeq = 0;
int gPeakMq2 = 0;
int gPeakMq5 = 0;
float gMaxDeltaMq2 = 0.0f;
float gMaxDeltaMq5 = 0.0f;
SensorFaultDetector gSensorFaultDetector;
SensorFaultCode gLastSensorFault = SENSOR_FAULT_NONE;

void IRAM_ATTR stimulusIsr() {
    portENTER_CRITICAL_ISR(&stateMux);
    if (!gStimulusPending && gStimulusIsrUs == 0) {
        gStimulusIsrUs = esp_timer_get_time();
        gStimulusPending = true;
    }
    portEXIT_CRITICAL_ISR(&stateMux);
}

static void copyTrialId(char* dst, size_t dstLen) {
    portENTER_CRITICAL(&stateMux);
    strlcpy(dst, gTrialId, dstLen);
    portEXIT_CRITICAL(&stateMux);
}

static void setTrialId(const char* value) {
    portENTER_CRITICAL(&stateMux);
    strlcpy(gTrialId, value, sizeof(gTrialId));
    portEXIT_CRITICAL(&stateMux);
}


static std::string currentTrialIdString() {
    char trialId[24];
    copyTrialId(trialId, sizeof(trialId));
    return std::string(trialId);
}

static void emitStateEvent() {
    const std::string line = serializeTrialState(MEP_DEVICE_ID, currentTrialIdString(), gFsm.state(), gRiskLevel);
    Serial.println(line.c_str());
}

static void emitTrialSummaryEvent() {
    TrialSummaryData summary;
    summary.deviceId = MEP_DEVICE_ID;
    summary.trialId = currentTrialIdString();
    summary.mode = gArchMode;
    summary.baselineMq2 = gBaselineMq2;
    summary.baselineMq5 = gBaselineMq5;
    summary.sdMq2 = gSdMq2;
    summary.sdMq5 = gSdMq5;
    summary.peakMq2 = gPeakMq2;
    summary.peakMq5 = gPeakMq5;
    summary.maxDeltaMq2 = gMaxDeltaMq2;
    summary.maxDeltaMq5 = gMaxDeltaMq5;
    summary.times = gTimes;
    summary.gpioMitigation = gTimes.t_actuation_gpio_us > 0;
    summary.physicalMitigationAvailable = false;
    const std::string line = serializeTrialSummary(summary);
    Serial.println(line.c_str());
}

static void applyHardwareOutputs(RiskLevel level, bool warningBlinkPhase) {
    const OutputState out = outputPolicy(level, warningBlinkPhase);
    digitalWrite(PIN_LED_GREEN, out.green ? HIGH : LOW);
    digitalWrite(PIN_LED_RED, out.red ? HIGH : LOW);
    digitalWrite(PIN_BUZZER, out.buzzer ? HIGH : LOW);
    digitalWrite(PIN_MITIGATION_FAN, out.mitigation ? HIGH : LOW);
    if (out.mitigation) {
        gTimes.recordActuation(esp_timer_get_time());
    }
}

static void computeMeanSd(const int* values, size_t n, float& mean, float& sd) {
    double sum = 0.0;
    for (size_t i = 0; i < n; ++i) sum += values[i];
    mean = static_cast<float>(sum / static_cast<double>(n));
    double sq = 0.0;
    for (size_t i = 0; i < n; ++i) {
        const double d = static_cast<double>(values[i]) - mean;
        sq += d * d;
    }
    sd = static_cast<float>(std::sqrt(sq / static_cast<double>(n > 1 ? n - 1 : 1)));
    if (sd < 1.0f) sd = 1.0f;
}

static bool acquireStableBaseline() {
    int first2[BASELINE_SAMPLES];
    int first5[BASELINE_SAMPLES];
    int verify2[BASELINE_SAMPLES];
    int verify5[BASELINE_SAMPLES];
    for (size_t i = 0; i < BASELINE_SAMPLES; ++i) {
        first2[i] = analogRead(PIN_MQ2_ADC);
        first5[i] = analogRead(PIN_MQ5_ADC);
        vTaskDelay(pdMS_TO_TICKS(SENSOR_PERIOD_MS));
    }
    computeMeanSd(first2, BASELINE_SAMPLES, gBaselineMq2, gSdMq2);
    computeMeanSd(first5, BASELINE_SAMPLES, gBaselineMq5, gSdMq5);

    for (size_t i = 0; i < BASELINE_SAMPLES; ++i) {
        verify2[i] = analogRead(PIN_MQ2_ADC);
        verify5[i] = analogRead(PIN_MQ5_ADC);
        vTaskDelay(pdMS_TO_TICKS(SENSOR_PERIOD_MS));
    }
    float verifyMean2 = 0, verifyMean5 = 0, ignoredSd2 = 0, ignoredSd5 = 0;
    computeMeanSd(verify2, BASELINE_SAMPLES, verifyMean2, ignoredSd2);
    computeMeanSd(verify5, BASELINE_SAMPLES, verifyMean5, ignoredSd5);
    return std::fabs(verifyMean2 - gBaselineMq2) <= PROVISIONAL_WASHOUT_K * gSdMq2 &&
           std::fabs(verifyMean5 - gBaselineMq5) <= PROVISIONAL_WASHOUT_K * gSdMq5;
}

static bool washoutStable(int raw2, int raw5) {
    return std::fabs(static_cast<float>(raw2) - gBaselineMq2) <= PROVISIONAL_WASHOUT_K * gSdMq2 &&
           std::fabs(static_cast<float>(raw5) - gBaselineMq5) <= PROVISIONAL_WASHOUT_K * gSdMq5;
}

static void enqueueTelemetry(int raw2, int raw5, float d2, float d5) {
    TelemetryFrame frame{};
    frame.seq = ++gTelemetrySeq;
    copyTrialId(frame.trialId, sizeof(frame.trialId));
    frame.mode = gArchMode;
    frame.rawMq2 = raw2;
    frame.rawMq5 = raw5;
    frame.baselineMq2 = gBaselineMq2;
    frame.baselineMq5 = gBaselineMq5;
    frame.deltaMq2 = d2;
    frame.deltaMq5 = d5;
    xQueueSend(telemetryQueue, &frame, 0);  // never block the critical loop

    // Direct USB serial stream for local observation and Python USB bridge
    JsonDocument doc;
    doc["event"] = "TELEMETRY";
    doc["device_id"] = MEP_DEVICE_ID;
    doc["seq"] = frame.seq;
    doc["trial_id"] = frame.trialId;
    doc["arch_mode"] = frame.mode == MODE_A1_CENTRALIZED ? "A1_CENTRALIZED" : "A2_EDGE";
    doc["raw_mq2"] = frame.rawMq2;
    doc["raw_mq5"] = frame.rawMq5;
    doc["baseline_mq2"] = frame.baselineMq2;
    doc["baseline_mq5"] = frame.baselineMq5;
    doc["delta_mq2"] = frame.deltaMq2;
    doc["delta_mq5"] = frame.deltaMq5;
    char buffer[256];
    serializeJson(doc, buffer, sizeof(buffer));
    Serial.println(buffer);
}

static void consumeCentralCommands() {
    RiskCommandFrame command{};
    while (xQueueReceive(riskCommandQueue, &command, 0) == pdTRUE) {
        const RiskLevel previousRisk = gRiskLevel;
        gRiskLevel = command.target;
        if (command.target == RISK_ALERT) {
            gTimes.recordDecision(esp_timer_get_time());
            gFsm.handle(EVT_ALERT);
        }
        applyHardwareOutputs(command.target, true);
        if (gRiskLevel != previousRisk) {
            emitStateEvent();
        }
    }
}

void sensorTask(void*) {
    gFsm.handle(EVT_BOOT_COMPLETE);
    Serial.println("{\"event\":\"BOOT\",\"device_id\":\"" MEP_DEVICE_ID "\",\"status\":\"WARMUP\",\"duration_ms\":5000}");
    vTaskDelay(pdMS_TO_TICKS(PROVISIONAL_WARMUP_MS));
    gFsm.handle(EVT_WARMUP_DONE);

    Serial.println("{\"event\":\"BASELINE\",\"device_id\":\"" MEP_DEVICE_ID "\",\"status\":\"ACQUIRING\"}");
    while (!acquireStableBaseline()) {
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
    gFsm.handle(EVT_BASELINE_STABLE, true);
    applyHardwareOutputs(RISK_NORMAL, false);
    emitStateEvent();

    uint32_t stableWashoutSamples = 0;
    for (;;) {
        bool stimulusNow = false;
        int64_t stimulusTs = 0;
        portENTER_CRITICAL(&stateMux);
        if (gStimulusPending) {
            stimulusNow = true;
            stimulusTs = gStimulusIsrUs;
            gStimulusPending = false;
        }
        portEXIT_CRITICAL(&stateMux);

        if (stimulusNow && !canAcceptStimulus(gFsm.state())) {
            // A premature sync edge must not latch the ISR timestamp forever.
            portENTER_CRITICAL(&stateMux);
            gStimulusIsrUs = 0;
            portEXIT_CRITICAL(&stateMux);
        }

        if (stimulusNow && canAcceptStimulus(gFsm.state())) {
            gTimes.reset();
            gPeakMq2 = 0;
            gPeakMq5 = 0;
            gMaxDeltaMq2 = 0.0f;
            gMaxDeltaMq5 = 0.0f;
            gTimes.recordStimulus(stimulusTs);
            gFsm.handle(EVT_STIMULUS);
            emitStateEvent();
        }

        const int raw2 = analogRead(PIN_MQ2_ADC);
        const int raw5 = analogRead(PIN_MQ5_ADC);
        const SensorFaultCode sensorFault = gSensorFaultDetector.update(raw2, raw5);
        if (sensorFault != SENSOR_FAULT_NONE) {
            if (sensorFault != gLastSensorFault) {
                const std::string fault = serializeFault(MEP_DEVICE_ID, currentTrialIdString(), sensorFaultName(sensorFault));
                Serial.println(fault.c_str());
            }
            gLastSensorFault = sensorFault;
            vTaskDelay(pdMS_TO_TICKS(SENSOR_PERIOD_MS));
            continue;  // isolate invalid input from classification and actuation
        }
        gLastSensorFault = SENSOR_FAULT_NONE;
        float inject2 = 0.0f;
        float inject5 = 0.0f;
        portENTER_CRITICAL(&stateMux);
        if (gFsm.state() == ST_TRIAL_ACTIVE || gFsm.state() == ST_ALERT_ACTIVE) {
            inject2 = gInjectDeltaMq2;
            inject5 = gInjectDeltaMq5;
        }
        portEXIT_CRITICAL(&stateMux);
        const float d2 = (static_cast<float>(raw2) - gBaselineMq2) + inject2;
        const float d5 = (static_cast<float>(raw5) - gBaselineMq5) + inject5;
        const bool alertThresholdCrossed = (d2 >= TH_ALERT_DELTA || d5 >= TH_ALERT_DELTA);
        if (gFsm.state() == ST_TRIAL_ACTIVE || gFsm.state() == ST_ALERT_ACTIVE) {
            if (raw2 > gPeakMq2) gPeakMq2 = raw2;
            if (raw5 > gPeakMq5) gPeakMq5 = raw5;
            if (d2 > gMaxDeltaMq2) gMaxDeltaMq2 = d2;
            if (d5 > gMaxDeltaMq5) gMaxDeltaMq5 = d5;
        }

        if ((gFsm.state() == ST_TRIAL_ACTIVE || gFsm.state() == ST_ALERT_ACTIVE) && alertThresholdCrossed) {
            gTimes.recordThreshold(esp_timer_get_time());
        }

        if (gArchMode == MODE_A2_EDGE) {
            const RiskLevel localRisk = computeRiskFromDeltas(d2, d5);
            const RiskLevel previousRisk = gRiskLevel;
            gRiskLevel = localRisk;
            if (localRisk == RISK_ALERT && gFsm.state() == ST_TRIAL_ACTIVE) {
                gTimes.recordDecision(esp_timer_get_time());
                gFsm.handle(EVT_ALERT);
            }
            applyHardwareOutputs(localRisk, ((millis() / 250U) % 2U) != 0U);
            if (gRiskLevel != previousRisk) {
                emitStateEvent();
            }
        } else {
            consumeCentralCommands();
        }

        enqueueTelemetry(raw2, raw5, d2, d5);

        bool endTrial = false;
        portENTER_CRITICAL(&stateMux);
        if (gEndTrialPending) {
            endTrial = true;
            gEndTrialPending = false;
            gStimulusPending = false;
            gStimulusIsrUs = 0;
            gInjectDeltaMq2 = 0.0f;
            gInjectDeltaMq5 = 0.0f;
        }
        portEXIT_CRITICAL(&stateMux);
        if (endTrial && (gFsm.state() == ST_TRIAL_ACTIVE || gFsm.state() == ST_ALERT_ACTIVE)) {
            emitTrialSummaryEvent();
            gFsm.handle(EVT_TRIAL_COMPLETE);
            gRiskLevel = RISK_NORMAL;
            applyHardwareOutputs(RISK_NORMAL, false);
            stableWashoutSamples = 0;
        }

        if (gFsm.state() == ST_WASHOUT) {
            if (washoutStable(raw2, raw5)) {
                ++stableWashoutSamples;
                if (stableWashoutSamples >= 5) {
                    gFsm.handle(EVT_WASHOUT_STABLE, true);
                    emitStateEvent();
                    portENTER_CRITICAL(&stateMux);
                    gStimulusIsrUs = 0;
                    portEXIT_CRITICAL(&stateMux);
                    stableWashoutSamples = 0;
                }
            } else {
                stableWashoutSamples = 0;
            }
        }

        const int64_t nextSampleUs = esp_timer_get_time() + static_cast<int64_t>(SENSOR_PERIOD_MS) * 1000LL;
        while (esp_timer_get_time() < nextSampleUs) {
            if (gArchMode == MODE_A1_CENTRALIZED) {
                consumeCentralCommands();
            }
            vTaskDelay(pdMS_TO_TICKS(2));
        }
    }
}

static void emitSerialAckOnly(uint32_t seq, const char* status, const char* reason) {
    const std::string payload = serializeAck(MEP_DEVICE_ID, currentTrialIdString(), seq, status, reason);
    Serial.println(payload.c_str());
}

static void publishAck(uint32_t seq, const char* status, const char* reason) {
    const std::string payload = serializeAck(MEP_DEVICE_ID, currentTrialIdString(), seq, status, reason);
    Serial.println(payload.c_str());
    if (ackQueue != nullptr) {
        AckFrame af{};
        strlcpy(af.json, payload.c_str(), sizeof(af.json));
        xQueueSend(ackQueue, &af, 0);
    }
}

static void handleConfig(JsonDocument& doc) {
    const char* cmd = doc["cmd"] | "";
    const uint32_t seq = doc["seq"] | 0U;
    if (strcmp(cmd, "PING_RTT") == 0) {
        publishAck(seq, "ACCEPTED", "PING_RTT");
    } else if (strcmp(cmd, "SCAN_WIFI") == 0) {
        WiFi.mode(WIFI_STA);
        const int n = WiFi.scanNetworks();
        JsonDocument resp;
        resp["event"] = "WIFI_SCAN";
        resp["device_id"] = MEP_DEVICE_ID;
        resp["wifi_connected"] = (WiFi.status() == WL_CONNECTED);
        resp["mqtt_connected"] = mqttClient.connected();
        resp["configured_ssid"] = gWifiSsid;
        resp["configured_host"] = gMqttHost;
        JsonArray arr = resp["nets"].to<JsonArray>();
        for (int i = 0; i < n && i < 15; ++i) {
            JsonObject item = arr.add<JsonObject>();
            item["ssid"] = WiFi.SSID(i);
            item["rssi"] = WiFi.RSSI(i);
            item["ch"] = WiFi.channel(i);
        }
        String out;
        serializeJson(resp, out);
        Serial.println(out);
        WiFi.scanDelete();
    } else if (strcmp(cmd, "SET_WIFI") == 0) {
        const char* ssid = doc["ssid"] | "";
        const char* pass = doc["password"] | "";
        const char* host = doc["mqtt_host"] | "";
        if (ssid[0] != '\0') {
            strlcpy(gWifiSsid, ssid, sizeof(gWifiSsid));
            strlcpy(gWifiPass, pass, sizeof(gWifiPass));
            if (host[0] != '\0') strlcpy(gMqttHost, host, sizeof(gMqttHost));
            gWifiReconfigPending = true;
            publishAck(seq, "ACCEPTED", "WIFI_UPDATED");
        } else {
            publishAck(seq, "REJECTED", "MISSING_SSID");
        }
    } else if (strcmp(cmd, "SET_TRIAL_CONFIG") == 0) {
        const char* trial = doc["trial_id"] | "";
        const char* arch = doc["arch_mode"] | "";
        if (gFsm.state() == ST_WASHOUT) {
            // Allow advancing to READY cleanly once clean air holds
            gFsm.handle(EVT_WASHOUT_STABLE, true);
        }
        if (!canConfigureTrial(gFsm.state())) {
            publishAck(seq, "REJECTED", "TRIAL_NOT_READY");
            return;
        }
        if (trial[0] == '\0') {
            publishAck(seq, "REJECTED", "MISSING_TRIAL_ID");
            return;
        }
        ArchMode requestedMode = gArchMode;
        if (!parseArchModeText(arch, requestedMode)) {
            publishAck(seq, "REJECTED", "INVALID_ARCH_MODE");
            return;
        }
        setTrialId(trial);
        gArchMode = requestedMode;
        portENTER_CRITICAL(&stateMux);
        gStimulusIsrUs = 0;
        gStimulusPending = false;
        gEndTrialPending = false;
        gInjectDeltaMq2 = 0.0f;
        gInjectDeltaMq5 = 0.0f;
        portEXIT_CRITICAL(&stateMux);
        gLastAcceptedCommandSeq = 0;
        emitSerialAckOnly(seq, "ACCEPTED", "TRIAL_CONFIGURED");
    } else if (strcmp(cmd, "TRIGGER_STIMULUS") == 0) {
        if (!canAcceptStimulus(gFsm.state())) {
            publishAck(seq, "REJECTED", "STIMULUS_NOT_READY");
            return;
        }
        const float reqD2 = doc["delta_mq2"] | 0.0f;
        const float reqD5 = doc["delta_mq5"] | 0.0f;
        portENTER_CRITICAL(&stateMux);
        gStimulusIsrUs = esp_timer_get_time();
        gInjectDeltaMq2 = reqD2;
        gInjectDeltaMq5 = reqD5;
        gStimulusPending = true;
        portEXIT_CRITICAL(&stateMux);
        emitSerialAckOnly(seq, "ACCEPTED", "STIMULUS_TRIGGERED");
    } else if (strcmp(cmd, "END_TRIAL") == 0) {
        if (!canEndTrial(gFsm.state())) {
            publishAck(seq, "REJECTED", "TRIAL_NOT_ACTIVE");
            return;
        }
        portENTER_CRITICAL(&stateMux);
        gEndTrialPending = true;
        portEXIT_CRITICAL(&stateMux);
        emitSerialAckOnly(seq, "ACCEPTED", "TRIAL_END_REQUESTED");
    } else {
        publishAck(seq, "REJECTED", "UNKNOWN_CONFIG_COMMAND");
    }
}

static void mqttCallback(MQTTClient*, char topic[], char bytes[], int length) {
    JsonDocument doc;
    const DeserializationError err = deserializeJson(doc, bytes, length);
    if (err) {
        publishAck(0, "REJECTED", "MALFORMED_JSON");
        return;
    }

    String topicText(topic);
    if (topicText.endsWith("/config")) {
        handleConfig(doc);
        return;
    }
    if (!topicText.endsWith("/command")) return;

    CommandEnvelope envelope;
    envelope.parsed = true;
    envelope.cmd = std::string((const char*)(doc["cmd"] | ""));
    envelope.deviceId = std::string((const char*)(doc["device_id"] | ""));
    envelope.trialId = std::string((const char*)(doc["trial_id"] | ""));
    envelope.targetState = std::string((const char*)(doc["target_state"] | ""));
    envelope.seq = doc["seq"] | 0U;

    char trialId[24];
    copyTrialId(trialId, sizeof(trialId));
    const CommandValidationCode validation = validateCommand(
        envelope, MEP_DEVICE_ID, trialId, gArchMode, gRiskLevel, gLastAcceptedCommandSeq
    );
    if (validation != CMD_ACCEPT) {
        publishAck(envelope.seq, "REJECTED", commandValidationReason(validation));
        return;
    }

    RiskCommandFrame frame{};
    if (envelope.cmd == "SET_RISK_STATE") {
        RiskLevel target = RISK_NORMAL;
        if (!parseRiskLevel(envelope.targetState, target)) {
            publishAck(envelope.seq, "REJECTED", "INVALID_TARGET_STATE");
            return;
        }
        frame = RiskCommandFrame{envelope.seq, target};
    } else {
        frame = RiskCommandFrame{envelope.seq, RISK_NORMAL};
    }
    if (xQueueSend(riskCommandQueue, &frame, 0) != pdTRUE) {
        publishAck(envelope.seq, "REJECTED", "COMMAND_QUEUE_FULL");
        return;
    }
    // Reserve the sequence on the communications core as soon as it is queued.
    // This prevents a rapid duplicate QoS delivery from entering the queue twice.
    gLastAcceptedCommandSeq = envelope.seq;
    publishAck(envelope.seq, "ACCEPTED", "COMMAND_QUEUED");
}

static bool ensureWifi() {
    static uint32_t lastAttempt = 0;
    if (gWifiReconfigPending) {
        gWifiReconfigPending = false;
        mqttClient.disconnect();
        WiFi.disconnect(true);
        mqttClient.begin(gMqttHost, MQTT_PORT, wifiClient);
        lastAttempt = 0;
    }
    if (WiFi.status() == WL_CONNECTED) return true;
    const uint32_t now = millis();
    if (now - lastAttempt >= 10000U || lastAttempt == 0U) {
        lastAttempt = now;
        WiFi.mode(WIFI_STA);
        WiFi.setSleep(false);
        if (strlen(gWifiPass) == 0) {
            WiFi.begin(gWifiSsid);
        } else {
            WiFi.begin(gWifiSsid, gWifiPass);
        }
    }
    return false;
}

static bool ensureMqtt() {
    static uint32_t lastAttempt = 0;
    if (mqttClient.connected()) return true;
    const uint32_t now = millis();
    if (now - lastAttempt < 1500U) return false;
    lastAttempt = now;

    String statusTopic = String("glp/") + MEP_DEVICE_ID + "/status";
    String clientId = String("mep_") + MEP_DEVICE_ID;
    const bool ok = mqttClient.connect(clientId.c_str());
    if (ok) {
        wifiClient.setNoDelay(true);
        String commandTopic = String("glp/") + MEP_DEVICE_ID + "/command";
        String configTopic = String("glp/") + MEP_DEVICE_ID + "/config";
        mqttClient.subscribe(commandTopic.c_str(), 1);
        mqttClient.subscribe(configTopic.c_str(), 1);
        mqttClient.publish(statusTopic.c_str(), "{\"online\":true}", true, 1);
    }
    return ok;
}

static void publishTelemetry(const TelemetryFrame& frame) {
    JsonDocument doc;
    doc["seq"] = frame.seq;
    doc["device_id"] = MEP_DEVICE_ID;
    doc["trial_id"] = frame.trialId;
    doc["arch_mode"] = frame.mode == MODE_A1_CENTRALIZED ? "A1_CENTRALIZED" : "A2_EDGE";
    doc["raw_mq2"] = frame.rawMq2;
    doc["raw_mq5"] = frame.rawMq5;
    doc["baseline_mq2"] = frame.baselineMq2;
    doc["baseline_mq5"] = frame.baselineMq5;
    doc["delta_mq2"] = frame.deltaMq2;
    doc["delta_mq5"] = frame.deltaMq5;
    char buffer[384];
    const size_t len = serializeJson(doc, buffer, sizeof(buffer));
    String topic = String("glp/") + MEP_DEVICE_ID + "/telemetry";
    mqttClient.publish(topic.c_str(), buffer, static_cast<int>(len), false, 0);
}

static void pollSerialCommands() {
    while (Serial.available() > 0) {
        String line = Serial.readStringUntil('\n');
        line.trim();
        if (line.length() == 0) continue;
        const bool isCommand = line.indexOf("\"target_state\"") >= 0 ||
                               line.indexOf("\"SET_RISK_STATE\"") >= 0 ||
                               line.indexOf("\"FAN_OFF\"") >= 0 ||
                               line.indexOf("\"MITIGATION_OFF\"") >= 0;
        char topicBuf[48];
        snprintf(topicBuf, sizeof(topicBuf), "glp/%s/%s", MEP_DEVICE_ID, isCommand ? "command" : "config");
        mqttCallback(nullptr, topicBuf, const_cast<char*>(line.c_str()), static_cast<int>(line.length()));
    }
}

void commTask(void*) {
    mqttClient.begin(gMqttHost, MQTT_PORT, wifiClient);
    mqttClient.onMessageAdvanced(mqttCallback);
    mqttClient.setKeepAlive(30);
    mqttClient.setTimeout(1200);
    String statusTopic = String("glp/") + MEP_DEVICE_ID + "/status";
    mqttClient.setWill(statusTopic.c_str(), "{\"online\":false}", true, 1);

    for (;;) {
        if (ensureWifi() && ensureMqtt()) {
            mqttClient.loop();
            AckFrame af{};
            while (ackQueue != nullptr && xQueueReceive(ackQueue, &af, 0) == pdTRUE) {
                String topic = String("glp/") + MEP_DEVICE_ID + "/ack";
                String payload(af.json);
                mqttClient.publish(topic.c_str(), payload.c_str(), false, 1);
            }
            TelemetryFrame frame{};
            while (xQueueReceive(telemetryQueue, &frame, 0) == pdTRUE) {
                publishTelemetry(frame);
            }
        } else {
            AckFrame droppedAck{};
            while (ackQueue != nullptr && xQueueReceive(ackQueue, &droppedAck, 0) == pdTRUE) {}
            TelemetryFrame dropped{};
            while (xQueueReceive(telemetryQueue, &dropped, 0) == pdTRUE) {}
        }
        vTaskDelay(pdMS_TO_TICKS(2));
    }
}

void setup() {
    Serial.begin(115200);
    pinMode(PIN_MQ2_ADC, INPUT);
    pinMode(PIN_MQ5_ADC, INPUT);
    pinMode(PIN_LED_GREEN, OUTPUT);
    pinMode(PIN_LED_RED, OUTPUT);
    pinMode(PIN_BUZZER, OUTPUT);
    pinMode(PIN_STIMULUS_SYNC, INPUT_PULLUP);
    pinMode(PIN_MITIGATION_FAN, OUTPUT);
    pinMode(PIN_ACTUATOR_FB, INPUT);
    applyHardwareOutputs(RISK_NORMAL, false);

    telemetryQueue = xQueueCreate(32, sizeof(TelemetryFrame));
    riskCommandQueue = xQueueCreate(8, sizeof(RiskCommandFrame));
    ackQueue = xQueueCreate(16, sizeof(AckFrame));
    if (telemetryQueue == nullptr || riskCommandQueue == nullptr || ackQueue == nullptr) {
        const std::string fault = serializeFault(MEP_DEVICE_ID, currentTrialIdString(), "QUEUE_ALLOCATION_FAILED");
        Serial.println(fault.c_str());
        return;
    }
    attachInterrupt(digitalPinToInterrupt(PIN_STIMULUS_SYNC), stimulusIsr, FALLING);

    xTaskCreatePinnedToCore(sensorTask, "mep_sensor", 8192, nullptr, 3, nullptr, SENSOR_CORE);
    xTaskCreatePinnedToCore(commTask, "mep_comm", 8192, nullptr, 1, nullptr, COMM_CORE);
}

void loop() {
    pollSerialCommands();
    vTaskDelay(pdMS_TO_TICKS(5));
}
