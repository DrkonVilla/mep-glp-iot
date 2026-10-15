#pragma once

#include <string>

#include "protocol.h"
#include "trial_fsm.h"

bool parseArchModeText(const std::string& text, ArchMode& out);
bool canConfigureTrial(FsmState state);
bool canEndTrial(FsmState state);
bool canAcceptStimulus(FsmState state);
