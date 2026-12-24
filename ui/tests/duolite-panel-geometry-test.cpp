#include "panel_geometry.h"
#include "soft.h"
#include "settings_viewport.h"
#include "touch_geometry.h"
#include <cassert>
#include <cstdio>
using namespace banana;

int main()
{
	constexpr PanelGeometry upper{1080,1920,270}, lower{1280,960,0};
	static_assert(upper.logicalWidth()==1920 && upper.logicalHeight()==1080);
	static_assert(lower.logicalWidth()==1280 && lower.logicalHeight()==960);
	static_assert(upper.canvasWidth(960)==1707 && lower.canvasWidth(960)==1280);
	assert(touchPanel("/sys/4a88000.i2c/a", "4c80000.i2c", "4a88000.i2c")==0);
	assert(touchPanel("/sys/4c80000.i2c/b", "4c80000.i2c", "4a88000.i2c")==1);
	assert(touchPanel("/sys/usb/tap", "4c80000.i2c", "4a88000.i2c")==-1);
	assert(touchPanel("/sys/4c80000.i2c/4a88000.i2c", "4c80000.i2c", "4a88000.i2c")==-1);
	assert(touchPanel("/sys/top", "bottom", "")==0);
	auto u = touchPoint(0,1,270,1707,960);
	auto v = touchPoint(1,0,270,1707,960);
	auto w = touchPoint(1,1,0,1280,960);
	assert(u.x==0 && u.y==0 && v.x==1706 && v.y==959 && w.x==1279 && w.y==959);
	assert(touchPoint(-0.5,2.0,270,1707,960).x==0);
	SoftBackend canvas(1280,960,1707);
	assert(canvas.width(0)==1707 && canvas.width(1)==1280);
	auto* pixels = canvas.canvas(1);
	for (int y=0; y<960; ++y)
		for (int x=0; x<1280; ++x) pixels[y*1280+x]=0xff000000u | (y<<11) | x;
	canvas.copyAcross(1,0);
	for (int y=0; y<960; ++y)
		for (int x=0; x<1707; ++x)
			assert(canvas.pixels(0)[y*1707+x] == pixels[y*1280+x*1280/1707]);
	auto d=canvas.takeDamage(0);
	assert(d.x1==1707 && d.y1==960);
	// Settings draws in the 1280px foreground space, with a full-width
	// backdrop. Main's overlay callback must see the real 1707px top.
	SettingsPageViewport page(canvas, 2.f);
	assert(page.active() && page.screenWidth(0)==1707 && page.screenWidth(1)==1280);
	canvas.overlay = [&](int screen) {
		assert(settingsPageOrigin(&page)==0);
		if (screen==0) {
			assert(page.centeredX(310.f, 2.f)==271.75f);
			page.fill(0, 0, 1, 1, rnds::Color::hex(0x00ff00));
		}
	};
	page.beginScreen(0);
	assert(page.origin()==213);
	page.fill(-page.origin(),0,1707,960,rnds::Color::hex(0x102030));
	page.pushClip(16,32,80,80);
	page.fill(0, 0, 200,200, rnds::Color::hex(0xff0000));
	page.popClip();
	page.endScreen();
	assert(canvas.pixels(0)[0]==0xff00ff00u);
	assert(canvas.pixels(0)[31 * 1707 + 229]==0xff102030u);
	assert(canvas.pixels(0)[32 * 1707 + 228]==0xff102030u);
	assert(canvas.pixels(0)[32 * 1707 + 229]==0xffff0000u);
	assert(canvas.pixels(0)[32 * 1707 + 309]==0xff102030u);
	assert(canvas.pixels(0)[32 * 1707 + 1706]==0xff102030u);
	page.beginScreen(1);
	assert(page.origin()==0);
	page.fill(24,24,2,2,rnds::Color::hex(0x0000ff));
	page.endScreen();
	assert(canvas.pixels(1)[24 * 1280 + 24]==0xff0000ffu);
	SoftBackend old(640,480);
	SettingsPageViewport unchanged(old,1.f);
	assert(!unchanged.active() && unchanged.centeredX(310.f,1.f)==165.f);
	puts("PASS native settings foreground, clip, backdrop, top OSD, and unchanged bottom/RGDS");
	puts("PASS physical/logical geometry, touch orientation/role, every resized pixel and per-panel stride");
}
