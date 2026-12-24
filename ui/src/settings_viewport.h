// Settings' 640x480 controls on a wider top canvas, without stretching the
// artwork or changing the bottom touch space. Backdrops and main overlays
// still paint in native canvas coordinates.
#pragma once
#include "../rnds/RndsUI.h"
#include <algorithm>
#include <cmath>

namespace banana
{
	class SettingsPageViewport final : public rnds::Backend
	{
	public:
		SettingsPageViewport(rnds::Backend& native, float scale)
			: native(native), offset(scale > 0 ? std::max(0, native.screenWidth(0) - (int)std::lround(640 * scale)) / 2 : 0) {}
		bool active() const { return offset != 0; }
		int origin() const { return !nativeOverlay && currentScreen() == 0 ? offset : 0; }
		int screenWidth(int screen) const override { return native.screenWidth(screen); }
		int currentScreen() const override { return native.currentScreen(); }
		rnds::TexPtr upload(const rnds::Bitmap& bmp, bool smooth) override { return native.upload(bmp, smooth); }
		void draw(const rnds::TexPtr& tex, float x, float y, float w, float h, const rnds::Color& tint) override
			{ native.draw(tex, x + origin(), y, w, h, tint); }
		void fill(float x, float y, float w, float h, const rnds::Color& color) override
			{ native.fill(x + origin(), y, w, h, color); }
		void pushClip(float x, float y, float w, float h) override { native.pushClip(x + origin(), y, w, h); }
		void popClip() override { native.popClip(); }
		void beginScreen(int screen) override { native.beginScreen(screen); }
		void endScreen() override
		{
			// SoftBackend invokes the main menu's OSD callback here. That
			// callback still sees the full canvas, not the translated page.
			struct Restore { bool& v; bool value; ~Restore() { v = value; } } restore{nativeOverlay, nativeOverlay};
			nativeOverlay = true;
			native.endScreen();
		}

	private:
		rnds::Backend& native;
		const int offset;
		bool nativeOverlay = false;
	};

	inline int settingsPageOrigin(const rnds::Backend* b)
	{
		const auto* page = dynamic_cast<const SettingsPageViewport*>(b);
		return page ? page->origin() : 0;
	}
}
