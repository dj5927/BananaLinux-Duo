#pragma once
#include <SDL3/SDL.h>
#include <map>

// One SDL event thread. Keep physical state separate while BananaFront owns input.
class LowerPad {
    struct Pad {
        bool suppress[SDL_GAMEPAD_BUTTON_COUNT]{};
        bool held[SDL_GAMEPAD_BUTTON_COUNT]{};
        bool blocked[SDL_GAMEPAD_AXIS_COUNT]{};
        Sint16 value[SDL_GAMEPAD_AXIS_COUNT]{};
    };
    std::map<SDL_JoystickID, Pad> pads;
    bool lower = false;

    static bool neutral(Sint16 value) {
        return value >= -4096 && value <= 4096;
    }

public:
    template<class Send>
    void route(bool requested, Send send) {
        if (requested == lower) return;
        lower = requested;
        if (!lower) return;
        for (auto &entry : pads) {
            auto &pad = entry.second;
            for (int i = 0; i < SDL_GAMEPAD_BUTTON_COUNT; ++i) {
                if (!pad.held[i]) continue;
                SDL_Event up{};
                up.type = SDL_EVENT_GAMEPAD_BUTTON_UP;
                up.gbutton.which = entry.first;
                up.gbutton.button = i;
                send(up);
                pad.held[i] = false;
                pad.suppress[i] = true;
            }
            for (int i = 0; i < SDL_GAMEPAD_AXIS_COUNT; ++i) {
                if (!pad.value[i]) continue;
                SDL_Event center{};
                center.type = SDL_EVENT_GAMEPAD_AXIS_MOTION;
                center.gaxis.which = entry.first;
                center.gaxis.axis = i;
                send(center);
                pad.blocked[i] = !neutral(pad.value[i]);
                pad.value[i] = 0;
            }
        }
    }

    bool consume(const SDL_Event &event) {
        switch (event.type) {
        case SDL_EVENT_GAMEPAD_BUTTON_DOWN:
        case SDL_EVENT_GAMEPAD_BUTTON_UP: {
            const auto button = event.gbutton.button;
            if (button >= SDL_GAMEPAD_BUTTON_COUNT || button == SDL_GAMEPAD_BUTTON_GUIDE)
                return true;
            auto &pad = pads[event.gbutton.which];
            auto &held = pad.held[button];
            const bool down = event.type == SDL_EVENT_GAMEPAD_BUTTON_DOWN;
            if (lower || pad.suppress[button]) {
                pad.suppress[button] = down;
                return true;
            }
            if (down == held) return true;
            held = down;
            return false;
        }
        case SDL_EVENT_GAMEPAD_AXIS_MOTION: {
            const auto i = event.gaxis.axis;
            if (i >= SDL_GAMEPAD_AXIS_COUNT) return true;
            auto &pad = pads[event.gaxis.which];
            if (lower || pad.blocked[i]) {
                pad.blocked[i] = !neutral(event.gaxis.value);
                return true;
            }
            pad.value[i] = event.gaxis.value;
            return false;
        }
        case SDL_EVENT_GAMEPAD_REMOVED:
            pads.erase(event.gdevice.which);
            return false;
        default:
            return false;
        }
    }
};
