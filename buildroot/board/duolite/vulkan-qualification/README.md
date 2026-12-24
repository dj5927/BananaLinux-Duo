# Engineering-only RetroArch native Vulkan candidate

The Lite ordinary runtime remains OpenGL ES/kms. The next separately
reviewed owner-clean compile profile may enable this build flag to
qualify the Vulkan code; do not ship the runtime, create its protected
marker or advertise Vulkan operation until physical proof and asset work. Ordinary RetroArch 1.22.2 KHR_display doesn't acquire the
existing DRM lease; its display iterator can retry any monitor and mistakes
the supported-display index for the plane index. The candidate changes
only the separately configured Lite Vulkan backend: exact live DSI-1
single-connector and CRTC lease, native 1080x1920 near 60Hz, acquire/get
extension before enumerating the matched display, no retry to another
display or non-DRM context. The explicit guarded pre-loader checks and
strict opt-in shim deny fallback to an unrestricted primary. The
production launcher still uses GLES and does not set the shim flag or
create the protected witness.

The exact Mesa 26.3.1 source has the required extension handlers, but
Turnip insists on matching DRM device identity and actual DRM master
rights and its WSI takes ownership of the acquired fd. A real Adreno
610 kernel lease, actual mode/plane admission, rendered game and OSD
orientation, shader Slang assets and real Slang compilation, UI lower
panel ownership, startup failure recovery to GLES, game exit and
relaunch must all be demonstrated. Generic donor ROCKNIX Vulkan support
cannot establish this dual-panel lease. No fallback compositor is added.

The stock shader-look launch system references GLSL presets; separate
verified compatible Slang presets are required before changing a Vulkan
game's looked-up preset. Do not silently feed a .glslp to Vulkan, assume
a file was compiled, or change saved preferences. UI/game hot-switch
work is independent of this compile candidate.
