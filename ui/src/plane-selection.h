#pragma once
#include <cstdint>
#include <vector>

namespace banana {
struct PrimaryPlaneCandidate {
    uint32_t id, possibleCrtcs, crtc;
    bool primary;
};

// A plane already bound to another CRTC must not be stolen. On cold start,
// reserve each selected free plane before choosing the other screen's plane.
inline uint32_t selectPrimaryPlane(const std::vector<PrimaryPlaneCandidate>& planes,
                                  uint32_t crtc, int index, uint32_t reserved = 0)
{
    if (index < 0 || index >= 32) return 0;
    uint32_t freePlane = 0;
    for (const auto& plane : planes) {
        if (!plane.primary || plane.id == reserved || !(plane.possibleCrtcs & (1u << index))) continue;
        if (plane.crtc == crtc) return plane.id;
        if (!plane.crtc && !freePlane) freePlane = plane.id;
    }
    return freePlane;
}

// Keep assignment on one DRM card, but do not let the first connector take
// the only legal CRTC of the second. Lists retain DRM resource preference.
inline bool selectPanelCrtcs(const std::vector<uint32_t>& first, const std::vector<uint32_t>& second,
                             uint32_t& firstChoice, uint32_t& secondChoice)
{
    for (uint32_t a : first) for (uint32_t b : second)
        if (a && b && a != b) { firstChoice = a; secondChoice = b; return true; }
    return false;
}
}
