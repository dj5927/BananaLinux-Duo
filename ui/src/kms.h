#pragma once
// banana-ui: both panels through KMS, with no compositor and no GPU. Each panel gets two dumb scanout buffers;
// present() copies the part that changed into the hidden one and flips to it on the next vblank.
#include <cstdint>
#include <string>
#include "colors.h"
#include "panel_geometry.h"
#include "home_flip_scheduler.h"
#include "home_frame_pacer.h"
#include "duo-display-trace.h"
#include "duo-first-present-trace.h"
#include "qt-diagnostic-flip.h"

namespace banana
{
	// a rectangle of a screen that changed: [x0, x1) x [y0, y1)
	struct Damage
	{
		int x0 = 0, y0 = 0, x1 = 0, y1 = 0;
		bool empty() const { return x0 >= x1 || y0 >= y1; }
		void add(const Damage& o)
		{
			if (o.empty()) return;
			if (empty()) { *this = o; return; }
			x0 = x0 < o.x0 ? x0 : o.x0; y0 = y0 < o.y0 ? y0 : o.y0;
			x1 = x1 > o.x1 ? x1 : o.x1; y1 = y1 > o.y1 ? y1 : o.y1;
		}
	};

	class Display
	{
	public:
		~Display() { close(); }
		// the first DRM device with two connected panels of top's connector type; top is the connector shown as the
		// top screen ("DSI-2" on the handheld; "Virtual-2" on QEMU's virtio GPU, see tools/qemu-boot.sh).
		// BANANA_BOTTOM selects an explicit second connector, including a different type and native size.
		bool open(const std::string& top, std::string& err, bool deferDuoModeset = false);
        bool duoLiteGeometry() const;
        void enableLiteVectorScanout(bool enabled) { liteVectorScanout=enabled; }
        bool beginQtDiagnostic();
        bool qtDiagnosticActive() const{return qtDiagnostic;}
        bool presentQtDiagnostic(const uint32_t* pixels,uint64_t sequence);
        uint64_t takeQtDiagnosticAck(){return qtFlip.take();}
        bool endQtDiagnostic();
        bool beginDuoGameReturn(); // exact released top lease and lower FB still ours
        bool presentFreshDuo(const uint32_t* const screens[2]); // fresh staged pixels before fallback modeset
		// the boot's early light-up (banana-ui --panels-on, from rcS's first lines): both panels powered up while the
		// rest of the boot runs; the master given up as soon as the modesets are queued, so the menu's own open() takes the
		// display over at once (the panels lit, no second power-up) whenever it comes
		bool handOver = false;
		void close(bool revokeBeforeFree = false);
		bool isOpen() const { return fd >= 0; }
		int width() const { return W; }
		int width(int screen) const { return canvasW[screen]; }
		int height() const { return H; }
		PanelGeometry geometry(int screen) const;
		int pollFd() const { return fd; }
		bool flipPending() const { return pending > 0 || homeFlip.anyPending(); }
		bool frameSubmitted() const { return submitted; } // a page flip or a synchronous modeset accepted pixels
		bool masterAtOpen = false;	// the master was had at open() (else another program still held it after the wait)
		int failedFlips = 0, failedSets = 0;	// page flips refused, and of those not put up by a modeset either (no master)
		// the composed screens (rows of width() words) and what changed on each since the last present
		bool present(const uint32_t* const screens[2], const Damage dmg[2], bool homeDamageTrial = false);
        bool homeAvailable() const;
        bool verifiedDuoMenuProfile() const;
        unsigned independentPendingMask() const {
            return homeActive ? (unsigned(homeFlip.pending(0)) | (unsigned(homeFlip.pending(1)) << 1)) : 0;
        }
        bool homeCanDraw() const;
        bool homeHasWork() const;
        bool presentHome(const uint32_t* const screens[2], const Damage dmg[2], bool partial);
        HomeFramePacer::Outcome homePresentOutcome() const { return homeOutcome; }
        void rearmDuoDisplayTrace() { duoTrace.rearmInteraction(); }
        void armDuoFirstPresent(DuoFirstPresentTrace::Kind kind, double originMs);
        void cancelDuoFirstPresent() { firstPresentTrace.reset(); }
        bool leaveHome(bool wait);
        void enableDuoDisplayTrace(bool enabled) { duoTrace.enabled = enabled; }
        void traceDuoDisplayView(DuoDisplayTrace::View view, unsigned composeUs=0) {
            duoTrace.scope = view;
            duoTrace.composeUs = composeUs;
        }
        void handleEvents();	// the flip events from pollFd()
		// after a resume or a lost master: show the current buffers again
		void restore();
		// after a game: the panels the menu owns (not a leased one) blacked at once, both buffers zeroed, the first
		// modeset up, front and pending reset. Whatever a game left on a panel (its last frame, a panel whose flip was
		// refused on the way back) is gone before the menu draws over it, so the launcher never shows stale game UI.
		void blank();
		// screen s's panel (its connector, CRTC and primary plane) leased to a program that draws on it itself (a
		// RetroArch game while the menu keeps the other panel for the game panel): the lease's fd, which is that
		// program's DRM device, or -1. present() and restore() leave the screen alone until close().
		int lease(int s);
		// EasyPSP owns both primaries; Banana keeps only the top menu overlay.
		int leaseEasyPspDuo();
        int leaseNativeNds();
        bool duoEasyRpgReady() const;
        int leaseEasyRpg();
		bool easyPspDuoLeased() const { return duoLeased; }
		// Native RPG menu: only the overlay plane reserved in the game's lease.
		bool prepareRpgMenu(int leaseFd);
		bool rpgMenuAvailable() const { return rpgFd>=0; }
		bool rpgMenuPresent(const uint32_t* pixels);
		// A small top-left widget; does not cover the game outside its bounds.
		bool rpgWidgetPresent(const uint32_t* pixels,int width,int height);
		bool rpgWidgetAlpha() const { return rpgAlpha; }
		void rpgMenuHide();
		void rpgMenuClose();
		int leasedScreen() const { return leased; }
        // Only while the leased renderer is paused and stopped by the OS host.
        void originalMenu(bool on);
        bool originalMenuActive() const { return menuOwnsLeased; }
        bool verifiedDuoTopLeaseProfile() const;
        void trialIsolateOriginalMenu(bool on) { isolateOriginalMenu = on; }
        bool originalFrameWasIsolated() const { return isolatedOriginalPresented; }
        bool reclaimAfterOriginalMenu(uint32_t retainedFb = 0, bool guestOwned = false);
        bool finishOriginalReturn(); // only after both fresh legacy flips have latched
        bool finishDuoUpperModeset(); // only after an exact lower ack and a rejected inactive upper
        bool duoFbneoOwnerReady() const;
        bool presentDuoFbneoLower(const uint32_t* pixels, uint32_t sequence);
        uint32_t takeDuoFbneoLowerAck() { uint32_t s=duoFbneoAck; duoFbneoAck=0; return s; }
        bool duoGbadsOwnerReady() const;
        uintptr_t presentDuoGbadsLower(const uint32_t* pixels);
        uintptr_t takeDuoGbadsLowerAck() { auto t=duoGbadsAck; duoGbadsAck=0; return t; }


		// the display controller's interrupt storm (VOP2 POST_BUF_EMPTY, a panel's scanout underflowing ~100k times a
		// second, seen after RetroArch's leased panel was given back): measured over 200 ms, and when it storms both
		// CRTCs are switched off and on again, the one thing that ends it. The rate after, or -1 when it was calm.
		long stormCheck();
		// the interrupts so far, for a cheap look every few seconds (-1: unknown)
		static long long vopIrqCount();
		// the screen colours (colors.h): the one table (GAMMA_LUT) on c.tableScreen()'s CRTC and none on the other; a
		// second screen corrected is corrected in present() instead. Neutral values: none on either. Kept, so a lease
		// takes the table to the game's screen. "" when it took, else what the kernel said
		std::string setColors(const ScreenColors& c);

	private:
        bool homeActive = false, homeDisabled = false;
        bool liteVectorScanout = false; // explicit Lite board/geometry opt-in only
        DuoDisplayTrace duoTrace;
        DuoFirstPresentTrace firstPresentTrace;
        void traceFirstAccepted(unsigned lane,uint64_t cookie);
        void traceFirstAck(unsigned lane,uint64_t cookie,unsigned sec,unsigned usec,unsigned sequence);
        void traceFirstModeset(unsigned lane);
        bool reportedMissingTraceCrtc = false;
        void traceDuoDisplayComplete(unsigned lane, unsigned sec, unsigned usec, unsigned sequence);
        HomeFlipScheduler<Damage> homeFlip{false};
        HomeFramePacer::Outcome homeOutcome=HomeFramePacer::Outcome::idle;
        bool submitted = false;
		struct Buf { uint32_t handle = 0, fb = 0, pitch = 0; uint64_t size = 0; uint8_t* map = nullptr; };
		struct Panel { uint32_t conn = 0, crtc = 0; std::string connName; uint8_t mode[68]; Buf buf[2]; int front = 0; Damage missed[2]; bool transformedValid[2] = {}; int setFails = 0; int width = 0, height = 0, rotation = 0; };
        void copyPanel(int s, Panel& panel, int back, const uint32_t* pixels, Damage d, bool partial);
		int fd = -1, W = 0, H = 0, pending = 0, leased = -1;
		// the screen colours asked for, and the screen whose frames present() corrects (the second one corrected: #74)
		ScreenColors colors;
		int softScreen = -1;
		ColorTable softTable;
		std::string applyColors(int prefer);
		bool menuOwnsLeased = false;
		int canvasW[2] = {};
		int lightWaiting = 0;	// lightBoth's flips still to come (a member: an event late past its wait lands here)
		Panel p[2];
        Panel originalPanel;
        bool isolateOriginalMenu = false, isolatedOriginalPresented = false;
        bool originalReturnPending = false, originalReturnAttempted = false;
        unsigned originalReturnSubmitted = 0, originalReturnAcknowledged = 0;
        bool duoGameReturn = false;
        int duoUpperFlipError = 0;
        uintptr_t originalReturnSequence = 0;
        uintptr_t originalReturnTicket[2] = {};
        uintptr_t duoFbneoTicket=0, duoFbneoCounter=0;
        uint32_t duoFbneoSequence=0, duoFbneoAck=0;
        uintptr_t duoGbadsTicket=0, duoGbadsCounter=0, duoGbadsAck=0;
        bool qtDiagnostic=false;
        QtDiagnosticFlip qtFlip;
        void resetOriginalReturn();
        void armOriginalReturn();
        bool singleLeaseReleased() const;
        uint32_t singleLessee = 0;
        void discardOriginalMenuBuffers();
		bool duoLeased=false;
		bool panelLeased(int s) const { return duoLeased || (s == leased && !menuOwnsLeased); }
		uint32_t leasedPrimary=0, leasedOverlay=0;
		int rpgFd=-1, rpgFront=-1;
		bool rpgAlpha=false;
		uint32_t rpgFormat=0;
		bool rpgPresent(const uint32_t* pixels,int width,int height,bool widget);
		Buf rpgBuf[2];
		uint32_t rpgZProp=0;
		uint64_t rpgZOld=0, rpgZSet=0;
		bool makeBuf(Buf& b, int width, int height);
		bool lightBoth();
		bool setCrtc(int s, uint32_t fb, const char* op);
		void freeBuf(Buf& b);
	};
}
