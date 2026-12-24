// SPDX-License-Identifier: GPL-2.0-or-later
// Native NDS source adapter pilot. No DRM open or modeset; do not link it
// into a released emulator until the dispatcher owns both exact outputs.
#pragma once
#include "../../ui/src/panel_geometry.h"
#include "../../ui/src/scanout.h"
#include "../../ui/src/touch_geometry.h"
#include <array>
#include <string_view>

namespace nds_lite {
using banana::PanelGeometry;
struct Output {
    std::string_view connector;
    PanelGeometry geometry;
    std::string_view touch;
};
constexpr Output top{"DSI-1", {1080,1920,270}, "4a88000.i2c"};
constexpr Output bottom{"DP-1", {1280,960,0}, "4c80000.i2c"};
inline bool exact(Output a, Output b) {
    auto equal=[](Output x, Output y) {
        return x.connector == y.connector && x.touch == y.touch &&
            x.geometry.physicalW == y.geometry.physicalW &&
            x.geometry.physicalH == y.geometry.physicalH &&
            x.geometry.rotation == y.geometry.rotation;
    };
    return equal(a,top) && equal(b,bottom);
}
inline bool leaseInventory(std::array<unsigned,6> ids, bool isMsm,
                           unsigned connectors, unsigned crtcs, unsigned primaryPlanes) {
    if (!isMsm || connectors!=2 || crtcs!=2 || primaryPlanes!=2) return false;
    for (size_t i=0;i<ids.size();++i) {
        if (!ids[i]) return false;
        for (size_t j=0;j<i;++j) if (ids[j]==ids[i]) return false;
    }
    return true; // typed, parent-verified inventory only; not a DRM lease grant
}
struct Stylus { bool valid; int x,y; };
inline Stylus stylus(std::string_view path, int px, int py, bool swapped) {
    const int panel=banana::touchPanel(path,bottom.touch,top.touch);
    if (panel < 0 || panel != (swapped ? 0 : 1)) return {false,0,0};
    const auto g=(panel==0 ? top : bottom).geometry;
    if (px<0 || py<0 || px>=g.physicalW || py>=g.physicalH) return {false,0,0};
    int x=px,y=py;
    if (g.rotation==270) { x=g.physicalH-1-py; y=px; }
    const int lw=g.logicalWidth(),lh=g.logicalHeight();
    int w=lw,h=lw*192/256;
    if(h>lh){h=lh;w=lh*256/192;}
    const int left=(lw-w)/2,above=(lh-h)/2;
    if(x<left || y<above || x>=left+w || y>=above+h) return {false,0,0};
    return {true,(x-left)*256/w,(y-above)*192/h};
}
inline bool present(Output out, uint8_t* dst, size_t pitch, const uint32_t* ds) {
    const auto g=out.geometry;
    if (!(exact(out,bottom)||exact(top,out)) || !dst || !ds ||
        (pitch%4) || pitch<(size_t)g.physicalW*4) return false;
    banana::fitScanout(dst,pitch,g.physicalW,g.physicalH,g.rotation,ds,256,192);
    return true;
}
}
