#pragma once
#include <map>

// Used exclusively by the owner SDL CPU loop. Never call InputManager from
// inside its hook: the dispatcher takes a non-recursive mutex.
class OwnerMenuPad {
    using Result = InputInterceptHook::CallbackResult;
    struct State {
        InputBindingKey key;
        bool blocked;
        bool centered;
    };
    std::map<u64,State> down;
    bool lower = false;

public:
    Result filter(InputBindingKey key, float value) {
        if (key.source_type != InputSourceType::SDL)
            return Result::ContinueProcessingEvent;
        const auto id = key.bits;
        auto it = down.find(id);
        const bool blocked = lower || (it != down.end() && it->second.blocked);
        const bool centered = key.source_subtype == InputSubclass::ControllerAxis &&
                              value >= -0.125f && value <= 0.125f;
        if (value == 0.0f || (blocked && centered)) {
            if (it != down.end()) down.erase(it);
        } else if (it == down.end()) {
            down.emplace(id, State{key,blocked,centered});
        } else {
            it->second.centered = centered;
        }
        return blocked ? Result::StopProcessingEvent : Result::ContinueProcessingEvent;
    }

    void enter() {
        if (lower) return;
        // Re-enter InvokeEvents only outside the hook. Its zero event removes
        // the tracked entry. Retain the physical hold separately until release.
        const auto saved = down;
        for (const auto &item : saved)
            if (!item.second.blocked)
                InputManager::InvokeEvents(item.second.key,0.0f);
        lower = true;
        for (const auto &item : saved)
            if (!item.second.centered) down[item.first] = State{item.second.key,true,false};
    }

    void leave() { lower = false; }
};
