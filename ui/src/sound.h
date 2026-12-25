#pragma once
// banana-ui: the theme's menu sounds (rnds/sounds/*.wav) through ALSA. The device is opened on the first sound, kept
// playing (silence between sounds, so the RG DS Plus's amplifiers stay started) and closed after 20 quiet seconds, and
// at once when a game starts (release()), so nothing holds the audio device while a game wants it. A launch's last cue
// (play(name, true)) closes it as soon as that sound has played out: on the RG DS Plus the close takes ~0.6 s (the
// aw88166 amplifiers' stop), which then runs during the launch animation's last frames instead of after them.
// A launch's cue plays over the sound before it (the "ready" chime A starts the launch with) instead of cutting it off;
// any other new sound cuts the one playing.
// The theme's sounds are loaded again when the theme changes (reload); the intro and the outro always play the menu's
// own sounds (playBase), whichever theme is chosen.
#include <atomic>
#include <condition_variable>
#include <chrono>
#include <cstdint>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

namespace banana
{
	class Sound
	{
	public:
		explicit Sound(const std::string& dir, bool duo = false, bool trace = false);
		~Sound();
		void play(const std::string& name, bool closeAfter = false);	// closeAfter: the device closed once it has played
		void playBase(const std::string& name) { play("base:" + name); }	// the menu's own sound, not the theme's
		void playAnimation(const std::string& name); // engine cues (not all own the launch handoff)
		void prime();  // Duo: reclaim after game, or warm a menu-owned PCM on its worker.
		void reload(const std::string& dir);	// the theme's sounds again (rnds::themeFiles: the theme changed)
		// Request close on the sound worker. Legacy wait is bounded; a
		// Duo game must check waitReleased before opening another owner.
		void release(bool wait = true);
		// Exact shared anchor can remain only after private guest admission.
		// allowShared=false forces ordinary direct route for isolated SAs.
		void releaseForGuest(bool wait, bool allowShared);
		bool waitReleased(int timeout_ms); // true after client release and validated route
		std::atomic<bool> enabled{true};
		std::atomic<float> gain{ 1.0f };	// Settings > Look & sound > Sound > Menu sounds: 1 Normal, less Quiet

	private:
		struct Clip { std::vector<int16_t> pcm; int rate = 44100, channels = 2; };
		std::map<std::string, std::shared_ptr<const Clip>> clips;	// (under m: reload swaps them while one may play)
		std::thread th;
		std::mutex m;
		std::condition_variable cv;
		std::shared_ptr<const Clip> queued;
		bool stop = false, closeNow = false, closeAfterQueued = false;
		const bool duoWarm, trace;
		bool duoOwned = true; // Under m. Only prime() after an explicit handoff can reclaim it.
		bool guestAudio = false, guestShared = false; // Under m, cleared after guest reap.
		void releaseImpl(bool wait,bool guest,bool allowShared);
		std::shared_ptr<const Clip> priming;
		bool primingRetried = false; // one recovery for an actual route change during setup
		std::chrono::steady_clock::time_point queuedAt;
		std::shared_ptr<const Clip> lastDuoCue;
		std::chrono::steady_clock::time_point lastDuoCueAt;
		bool duoQueuedBehindCue = false;
		void run();
		void runDuo();
	};
}
