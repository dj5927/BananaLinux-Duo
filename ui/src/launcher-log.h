// SPDX-License-Identifier: MIT
#pragma once
#include <istream>
#include <string>

namespace banana {
// Only the preview goes to the UI. Preserve the full on-card log.
// getline() followed by a size check still reads an entire giant line.
inline std::string launcherPreview(std::istream& stream)
{
    constexpr std::size_t limit = 16 * 1024;
    std::string text(limit, '\0');
    stream.read(text.data(), limit);
    text.resize(static_cast<std::size_t>(stream.gcount()));
    if (!text.empty() && text.size() < limit && text.back() != '\n')
        text += '\n';
    return text;
}
}
