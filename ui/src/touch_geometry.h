#pragma once
#include <algorithm>
#include <string_view>

namespace banana
{
    // On a board with two explicit touchscreen paths, an unrelated tablet
    // or USB digitizer must not take a built-in panel's touch role.
    inline int touchPanel(std::string_view path, std::string_view bottom, std::string_view top)
    {
        const bool lo = !bottom.empty() && path.find(bottom) != path.npos;
        if (top.empty()) return lo ? 1 : 0; // RG DS/QEMU legacy discovery
        const bool hi = path.find(top) != path.npos;
        return lo == hi ? -1 : lo ? 1 : 0;
    }

    struct TouchPoint { float x, y; };

    // Inverse of fitScanout's clockwise rotation, in the screen's own canvas.
    inline TouchPoint touchPoint(float x, float y, int rotation, int width, int height)
    {
        x = std::clamp(x, 0.0f, 1.0f);
        y = std::clamp(y, 0.0f, 1.0f);
        float oldX = x;
        if (rotation == 270) { x = 1 - y; y = oldX; }
        else if (rotation == 90) { x = y; y = 1 - oldX; }
        else if (rotation == 180) { x = 1 - x; y = 1 - y; }
        return { x * std::max(0, width - 1), y * std::max(0, height - 1) };
    }
}
