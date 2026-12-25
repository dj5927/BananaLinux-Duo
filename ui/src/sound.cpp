#include "sound.h"
#include "../rnds/RndsUI.h"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstring>
#ifdef BANANA_ALSA
#include <alsa/asoundlib.h>
#include "menu_pcm_recovery.h"
#include "duolite_shared_audio.h"
#include <sys/stat.h>
#endif

namespace banana
{
	// 16-bit PCM WAV only (what rnds/gen_sounds.py writes)
	static bool loadWav(const std::string& path, std::vector<int16_t>& pcm, int& rate, int& channels)
	{
		FILE* f = fopen(path.c_str(), "rb");
		if (!f) return false;
		std::vector<uint8_t> b;
		uint8_t buf[4096];
		size_t n;
		while ((n = fread(buf, 1, sizeof buf, f)) > 0) b.insert(b.end(), buf, buf + n);
		fclose(f);
		if (b.size() < 44 || memcmp(b.data(), "RIFF", 4) || memcmp(b.data() + 8, "WAVE", 4)) return false;
		size_t at = 12;
		int bits = 0;
		while (at + 8 <= b.size())
		{
			uint32_t len = b[at + 4] | (b[at + 5] << 8) | (b[at + 6] << 16) | ((uint32_t)b[at + 7] << 24);
			const uint8_t* c = b.data() + at + 8;
			if (!memcmp(b.data() + at, "fmt ", 4) && len >= 16)
			{
				if (len > b.size() - at - 8) return false;	// (a chunk that says more than the file holds)
				channels = c[2] | (c[3] << 8);
				rate = c[4] | (c[5] << 8) | (c[6] << 16) | ((uint32_t)c[7] << 24);
				bits = c[14] | (c[15] << 8);
			}
			else if (!memcmp(b.data() + at, "data", 4))
			{
				if (bits != 16 || channels < 1 || channels > 8 || rate < 8000 || rate > 192000) return false;
				len = (uint32_t)std::min<size_t>(len, b.size() - at - 8);
				pcm.resize(len / 2);
				memcpy(pcm.data(), c, pcm.size() * 2);
				return true;
			}
			// (any other chunk: one that says more than the file holds ends it. Added as it was, a LIST chunk of
			// 0xfffffff8 bytes wrapped the 32-bit sum back to where it stood: the menu read a theme's sounds for ever,
			// before its first frame, at every start)
			if (len > b.size() - at - 8) return false;
			at += 8 + (size_t)len + (len & 1);
		}
		return false;
	}

#ifdef BANANA_ALSA
	// The menu plays on the same device as the games, and the RG DS Plus's amplifier is a 48 kHz part: anything else
	// is resampled there by alsa-lib's linear converter (the image has no speexrate). Convert each clip once, here,
	// so the stream is always 48 kHz and no plug resampler is involved.
	static void to48k(std::vector<int16_t>& pcm, int& rate, int channels)
	{
		if (rate == 48000 || channels < 1 || pcm.size() / channels < 2) return;
		size_t frames = pcm.size() / channels, n = (size_t)((double)frames * 48000 / rate);
		std::vector<int16_t> out(n * channels);
		for (size_t i = 0; i < n; i++)
		{
			double x = (double)i * rate / 48000;
			size_t j = (size_t)x;
			double f = x - j;
			if (j + 1 >= frames) { j = frames - 2; f = 1; }
			for (int c = 0; c < channels; c++)
				out[i * channels + c] = (int16_t)(pcm[j * channels + c] + (pcm[(j + 1) * channels + c] - pcm[j * channels + c]) * f);
		}
		pcm.swap(out);
		rate = 48000;
	}
#endif

	Sound::Sound(const std::string& dir, bool duo, bool requestedTrace)
		: duoWarm(duo), trace(requestedTrace)
	{
		reload(dir);
		th = std::thread([this] { if (duoWarm) runDuo(); else run(); });
	}

	void Sound::reload(const std::string& dir)
	{
		std::map<std::string, std::shared_ptr<const Clip>> got;
		auto load = [&](const std::string& path, const std::string& key)
		{
			auto c = std::make_shared<Clip>();
			if (!loadWav(path, c->pcm, c->rate, c->channels)) return false;
#ifdef BANANA_ALSA
			to48k(c->pcm, c->rate, c->channels);
			if (duoWarm && c->channels == 1)
			{
				std::vector<int16_t> stereo;
				stereo.reserve(c->pcm.size() * 2);
				for (int16_t sample : c->pcm) { stereo.push_back(sample); stereo.push_back(sample); }
				c->pcm.swap(stereo);
				c->channels = 2;
			}
#endif
			got[key] = c;
			return true;
		};
		for (const char* n : { "scroll", "select", "back", "fav", "ready", "insert", "notify" })
		{
			// the menu's own sound, for the intro and the outro ("base:"), whatever the theme
			load(dir + "/" + n + ".wav", std::string("base:") + n);
			// a theme's own sound for it (rnds::themeFiles; "off": none), else the menu's (one that doesn't load: the
			// menu's)
			auto own = rnds::themeFiles.sounds.find(n);
			if (own != rnds::themeFiles.sounds.end() && own->second == "off") continue;
			if (own != rnds::themeFiles.sounds.end() && load(own->second, n)) continue;
			auto base = got.find(std::string("base:") + n);
			if (base != got.end()) got[n] = base->second;
		}
		std::lock_guard<std::mutex> l(m);
		clips.swap(got);
	}

	Sound::~Sound()
	{
		{
			std::lock_guard<std::mutex> l(m);
			stop = true;
		}
		cv.notify_all();
		if (th.joinable()) th.join();
	}

	void Sound::play(const std::string& name, bool closeAfter)
	{
		if (!enabled) return;
		{
			std::lock_guard<std::mutex> l(m);
			if (duoWarm && (!duoOwned || stop)) return;
			auto it = clips.find(name);
			if (it == clips.end() || (duoWarm && it->second->pcm.empty())) return;
			if (duoWarm) {
				const auto now = std::chrono::steady_clock::now();
				if (it->second == lastDuoCue && now - lastDuoCueAt < std::chrono::milliseconds(45)) return;
				lastDuoCue = it->second;
				lastDuoCueAt = queuedAt = now;
				duoQueuedBehindCue = false;
			}
			queued = it->second;
			closeAfterQueued = closeAfter;
		}
		cv.notify_all();
	}

	void Sound::playAnimation(const std::string& name)
	{
		if (!duoWarm) { play(name, true); return; }
		if (name == "insert") {
			// The launch already has its single ready cue. If the theme
			// disables it, let its remaining insert cue be the fallback.
			std::lock_guard<std::mutex> l(m);
			if (auto ready = clips.find("ready"); ready != clips.end() && !ready->second->pcm.empty()) return;
		}
		// Ready/insert are launch cues; release after one full cue and
		// its tail, concurrently with the launch animation. Ordinary
		// folder/favourite cues retain the warm PCM.
		play(name, name == "ready" || name == "insert");
	}

	void Sound::prime()
	{
#ifdef BANANA_ALSA
		if (!duoWarm) return;
		DuoSharedAnchor::setExclusive(false);
		{
			std::lock_guard<std::mutex> l(m);
			duoOwned = true; guestAudio = guestShared = false;
			if (!enabled || stop || priming || queued) return;
			auto it = clips.find("scroll");
			if (it == clips.end()) it = clips.find("select");
			if (it == clips.end()) it = clips.find("base:scroll");
			if (it == clips.end() || it->second->pcm.empty()) return;
			priming = it->second;
			primingRetried = false;
		}
		cv.notify_all();
#endif
	}

	void Sound::release(bool wait) { releaseImpl(wait,false,false); }
	void Sound::releaseForGuest(bool wait,bool allowShared) { releaseImpl(wait,true,allowShared); }
	void Sound::releaseImpl(bool wait,bool guest,bool allowShared)
	{
#ifdef BANANA_ALSA
		if(duoWarm&&guest)DuoSharedAnchor::setExclusive(!allowShared);
#endif
		{
			std::lock_guard<std::mutex> l(m);
			closeNow = true;
			queued.reset();
			if (duoWarm) { duoOwned = false; guestAudio=guest; guestShared=guest&&allowShared; priming.reset(); lastDuoCue.reset(); duoQueuedBehindCue = false; }
		}
		cv.notify_all();
		if (!wait) return;
		if (duoWarm)
		{
			if (!waitReleased(500) && trace)
				std::fprintf(stderr, "menu-audio release_wait_ms=500 pending=1\n");
			return;
		}
		// wait until the device is closed
		for (int i = 0; i < 100; i++)
		{
			{
				std::lock_guard<std::mutex> l(m);
				if (!closeNow) return;
			}
			std::this_thread::sleep_for(std::chrono::milliseconds(5));
		}
	}

	bool Sound::waitReleased(int timeout_ms)
	{
		std::unique_lock<std::mutex> l(m);
		return cv.wait_for(l,std::chrono::milliseconds(std::max(0,timeout_ms)),
		                   [this] { return !closeNow; });
	}

	void Sound::run()
	{
#ifdef BANANA_ALSA
		// While the device is open the stream never stops: after a sound, silence follows, until QUIET with nothing to
		// play. The RG DS Plus's speaker amplifiers (aw88166) are started by their driver when the stream powers up,
		// and the first try fails because the I2S clock isn't running yet; the next try is ~0.4 s later and finds no
		// clock either if a short click has already ended, so an amplifier gave up for the whole time the device was
		// open (one speaker, or none). A running stream lets the retry find its clock. Writing 10 ms at a time also
		// lets a new sound cut the one playing (a held direction scrolls fast) within the 30 ms buffer.
		const auto QUIET = std::chrono::seconds(20);
		snd_pcm_t* pcm = nullptr;
		int openRate = 0, openCh = 0;
		std::vector<int16_t> silence;
		auto closeDev = [&] { if (pcm) { snd_pcm_drop(pcm); snd_pcm_close(pcm); pcm = nullptr; } };
		// Where sound plays (speakers or headphones) is bananad's /run/banana/asound.conf, which it replaces when the
		// jack changes. alsa-lib reads its configuration once per process (a file it loaded through a hook, as
		// /etc/asound.conf is, isn't looked at again), so a change means: close, forget the configuration, open again.
		auto routeId = [] { struct stat st; return stat("/run/banana/asound.conf", &st) ? 0LL : (long long)st.st_ino * 1000003LL + st.st_mtim.tv_sec * 1000000000LL + st.st_mtim.tv_nsec; };
		long long routeLoaded = routeId();
		int routeCheck = 0;
		std::shared_ptr<const Clip> cur;
		size_t at = 0;			// cur's next frame
		// the sound cur cut in on, when cur is a launch's last cue (the cartridge's click): played on under it to its end
		// instead of cut off. A starts the launch with the "ready" chime (0.46 s) and the click comes ~140 ms later since
		// the insert plays 3x as fast (0.5.0): the chime was cut off after a third of it (QA #12)
		std::shared_ptr<const Clip> under;
		size_t underAt = 0;
		std::vector<int16_t> mixed;
		bool closeAfter = false;	// cur was a launch's last cue: the device closes once it has played out
		int tail = -1;			// then the 10 ms blocks of silence still to write before the close
		// (150 ms: ALSA's 30 ms buffer and what the speaker amplifiers keep after it, so the chime's end is heard; the
		// launch's own close cut it off, testers said)
		const int TAIL = 15;
		bool closing = false;	// release() asked while a sound played: the close once it has played out
		auto lastSound = std::chrono::steady_clock::now();
		for (;;)
		{
			std::shared_ptr<const Clip> next;
			{
				std::unique_lock<std::mutex> l(m);
				if (!pcm) cv.wait(l, [this] { return stop || closeNow || queued; });	// closed: nothing to do
				if (stop) break;
				if (closeNow)	// a game is starting: the device closed, after the sound still playing (the chime)
				{
					if (pcm && (cur || under || tail > 0)) closing = true;
					else { closeDev(); cur = under = nullptr; tail = -1; closeAfter = closing = false; closeNow = false; continue; }
				}
				next = std::move(queued);
				if (next) { closeAfter = closeAfterQueued; tail = -1; }
			}
			if (!next && !cur && !under && tail == 0)
			{
				closeDev();
				tail = -1;
				closeAfter = closing = false;
				std::lock_guard<std::mutex> l(m);
				closeNow = false;
				continue;
			}
			auto now = std::chrono::steady_clock::now();
			if (next)
			{
				const Clip& c = *next;
				// (only a launch's cue plays over the sound before it; any other cuts it, as a held direction's scroll must)
				bool keep = closeAfter && cur && pcm && openRate == c.rate && openCh == c.channels;
				if (keep) { under = cur; underAt = at; }
				else under = nullptr;
				if (pcm && (openRate != c.rate || openCh != c.channels)) closeDev();
				if (!pcm)
				{
					if (long long r = routeId(); r != routeLoaded) { snd_config_update_free_global(); routeLoaded = r; }
					if (snd_pcm_open(&pcm, "default", SND_PCM_STREAM_PLAYBACK, 0) < 0) { pcm = nullptr; continue; }
					if (snd_pcm_set_params(pcm, SND_PCM_FORMAT_S16_LE, SND_PCM_ACCESS_RW_INTERLEAVED, c.channels, c.rate, 1, 30000) < 0)
					{
						snd_pcm_close(pcm); pcm = nullptr; continue;
					}
					openRate = c.rate; openCh = c.channels;
					silence.assign((size_t)(openRate / 100) * openCh, 0);
				}
				cur = std::move(next);
				at = 0;
				lastSound = now;
			}
			else if (!cur && !under && now - lastSound >= QUIET) { closeDev(); continue; }
			// the jack changed while the stream runs (every 250 ms): the next sound opens where sound plays now
			if (++routeCheck >= 25) { routeCheck = 0; if (routeId() != routeLoaded) { closeDev(); cur = under = nullptr; continue; } }
			// the next 10 ms: the sound's, or silence
			const int16_t* p = silence.data();
			std::shared_ptr<const Clip> playing;	// keep the samples alive until snd_pcm_writei returns
			snd_pcm_sframes_t frames = (snd_pcm_sframes_t)(silence.size() / openCh);
			if (cur && !under)
			{
				size_t total = cur->pcm.size() / openCh;
				frames = (snd_pcm_sframes_t)std::min<size_t>((size_t)frames, total - at);
				p = cur->pcm.data() + at * openCh;
				if (float g = gain; g < 0.999f)	// (Quiet: the block scaled, the clip itself as it was loaded)
				{
					mixed.resize((size_t)frames * openCh);
					for (size_t i = 0; i < mixed.size(); i++) mixed[i] = (int16_t)(p[i] * g);
					p = mixed.data();
				}
				at += (size_t)frames;
				if (at >= total) { playing = std::move(cur); lastSound = now; if (closeAfter || closing) tail = TAIL; }
			}
			else if (cur || under)
			{
				// both: summed (clipped) over the longer of what is left of them in this block
				std::vector<int32_t> acc(silence.size(), 0);
				size_t n = 0;
				auto add = [&](std::shared_ptr<const Clip>& c, size_t& a)
				{
					if (!c) return;
					size_t total = c->pcm.size() / openCh, k = std::min<size_t>((size_t)frames, total - a);
					for (size_t i = 0; i < k * openCh; i++) acc[i] += c->pcm[a * openCh + i];
					a += k; n = std::max(n, k);
					if (a >= total) c = nullptr;
				};
				add(cur, at);
				add(under, underAt);
				mixed.resize(n * openCh);
				const float g = gain;
				for (size_t i = 0; i < mixed.size(); i++) mixed[i] = (int16_t)std::min(32767, std::max(-32768, (int32_t)(acc[i] * g)));
				p = mixed.data();
				frames = (snd_pcm_sframes_t)n;
				if (!cur && !under) { lastSound = now; if (closeAfter || closing) tail = TAIL; }
			}
			else if (tail > 0) tail--;
			while (frames > 0)
			{
				snd_pcm_sframes_t w = snd_pcm_writei(pcm, p, (snd_pcm_uframes_t)frames);	// blocks while the buffer is full
				if (w < 0) { if (snd_pcm_recover(pcm, (int)w, 1) < 0) { closeDev(); cur = under = nullptr; break; } continue; }
				frames -= w; p += w * openCh;
			}
		}
		closeDev();
#else
		std::unique_lock<std::mutex> l(m);
		for (;;)
		{
			cv.wait(l, [this] { return stop || closeNow || queued; });
			if (stop) break;
			closeNow = false;
			queued.reset();
		}
#endif
	}
	void Sound::runDuo()
	{
#ifdef BANANA_ALSA
		// Only SM6125 Duo Lite calls this worker. Bounded silence starts
		// the PCM before interactive playback and keeps the mixer format
		// stable across ordinary mono/stereo cues; no driver gain changes.
		const auto QUIET = std::chrono::seconds(60);
		using Clock = std::chrono::steady_clock;
		auto millis = [](auto dt) { return std::chrono::duration_cast<std::chrono::milliseconds>(dt).count(); };
		snd_pcm_t* pcm = nullptr;
		int openRate = 0, openCh = 0;
		std::vector<int16_t> silence;
		bool warmOnly = false, markFirst = false;
		std::chrono::steady_clock::time_point warmUntil, firstRequest;
		constexpr auto PRIME_WINDOW = std::chrono::milliseconds(60000);
		DuoSharedAnchor anchor(trace);
		Clock::time_point lastCueEnd{};
		auto closeDev = [&] {
			lastCueEnd = {};
			// Never perform shutdown, which may wait for the codec, under m.
			if (pcm)
			{
				const auto start = Clock::now();
				const int dropRc=snd_pcm_drop(pcm);
				const auto dropped = Clock::now();
				// ALSA 1.2.15.3 snd_pcm_close already calls hw_free when
				// setup is true; explicitly separate that same step for
				// the next on-device trace. hw_free clears setup, so it
				// is not repeated on success. Always close even on error.
				const int freeRc=dropRc<0 ? dropRc : snd_pcm_hw_free(pcm);
				const auto released=Clock::now();
				const int closeRc=snd_pcm_close(pcm);
				pcm = nullptr;
				if (trace) std::fprintf(stderr, "menu-audio drop_ms=%lld hw_free_ms=%lld close_ms=%lld drop_rc=%d free_rc=%d close_rc=%d\n",
					(long long)millis(dropped - start), (long long)millis(released - dropped),
					(long long)millis(Clock::now() - released),dropRc,freeRc,closeRc);
			}
			warmOnly = markFirst = false;
		};
		// Where sound plays (speakers or headphones) is bananad's /run/banana/asound.conf, which it replaces when the
		// jack changes. alsa-lib reads its configuration once per process (a file it loaded through a hook, as
		// /etc/asound.conf is, isn't looked at again), so a change means: close, forget the configuration, open again.
#ifndef BANANA_MENU_AUDIO_TEST_ROUTE
		constexpr const char* routePath = "/run/banana/asound.conf";
#else
		constexpr const char* routePath = BANANA_MENU_AUDIO_TEST_ROUTE;
#endif
		// bananad replaces this file atomically, including identical startup
		// routes. Follow real route changes, not the lifetime of its inode.
		auto routeId = [&] {
			struct stat st;
			return stat(routePath, &st) ? 0ULL :
				(uint64_t)st.st_ino * 1000003ULL + (uint64_t)st.st_mtim.tv_sec * 1000000000ULL + st.st_mtim.tv_nsec;
		};
		uint64_t routeSeen = 0;
		std::string routeConf, openedConf;
		auto refreshRoute = [&] {
			const auto stamp = routeId();
			if (stamp == routeSeen) return;
			routeSeen = stamp;
			char buf[1024];
			FILE* file = std::fopen(routePath, "rb");
			if (!file) { routeConf.clear(); return; }
			const size_t n = std::fread(buf, 1, sizeof buf, file);
			std::fclose(file);
			routeConf = n < sizeof buf ? std::string(buf, n) : std::string();
		};
		auto routeChanged = [&] {
			refreshRoute();
			return routeConf != openedConf;
		};
		auto routeReady = [&] {
			refreshRoute();
			if(anchor.claimsShared(routeConf)&&!anchor.route(routeConf)){
				anchor.fail();return false; // malformed candidate must never open mixed/direct concurrently
			}
			// No hardware until bananad has published a route. ALSA's null
			// plugin does not pace silence writes and cannot play a real cue.
			return !anchor.pending() && !routeConf.empty() && routeConf.find("playback.pcm \"null\"") == std::string::npos;
		};
		auto cancelling = [&] {
			std::lock_guard<std::mutex> l(m);
			return stop || closeNow || !enabled;
		};
		auto routePoll = Clock::now();
		auto openDev = [&](const Clip& c, const char* reason) {
			const auto config = Clock::now();
			if (!routeReady() || cancelling()) return false;
			if (anchor.route(routeConf) && !anchor.ensure(routeConf)) return false;
			if (openedConf != routeConf) snd_config_update_free_global();
			openedConf = routeConf;
			const auto start = Clock::now();
			const int opened = snd_pcm_open(&pcm, "default", SND_PCM_STREAM_PLAYBACK, SND_PCM_NONBLOCK);
			const auto setup = Clock::now();
			// Do not begin expensive DSP setup if a game asked for the device
			// while ALSA's open was in progress.
			const int rc = opened < 0 ? opened : cancelling() ? -ECANCELED :
				snd_pcm_set_params(pcm, SND_PCM_FORMAT_S16_LE, SND_PCM_ACCESS_RW_INTERLEAVED, c.channels, c.rate, 1, 30000);
			if (trace)
				std::fprintf(stderr, "menu-audio %s config_ms=%lld open_ms=%lld setup_ms=%lld rate=%d channels=%d rc=%d\n", reason,
					(long long)millis(start - config), (long long)millis(setup - start),
					(long long)millis(Clock::now() - setup), c.rate, c.channels, rc);
			if (rc < 0 || cancelling() || routeChanged())
			{
				if (opened >= 0) closeDev();
				if(rc<0 && !cancelling() && !routeChanged() && anchor.active())anchor.fail();
				pcm = nullptr;
				return false;
			}
			openRate = c.rate; openCh = c.channels;
			silence.assign((size_t)(openRate / 100) * openCh, 0);
			return true;
		};
		std::shared_ptr<const Clip> cur;
		size_t at = 0;
		std::vector<int16_t> mixed;
		bool closeAfter = false;	// cur was a launch's last cue: the device closes once it has played out
		int tail = -1;			// then the 10 ms blocks of silence still to write before the close
		// (150 ms: ALSA's 30 ms buffer and what the speaker amplifiers keep after it, so the chime's end is heard; the
		// launch's own close cut it off, testers said)
		const int TAIL = 15;
		bool closing = false;	// release() asked while a sound played: the close once it has played out
		auto lastSound = Clock::now();
		auto notReadySince = Clock::time_point{};
		std::shared_ptr<const Clip> format;
		auto releaseShared = [&](bool guest,bool share) {
			if(!guest){anchor.close();return true;}
			if(!anchor.allowed()){
				anchor.close();
				refreshRoute();
				if(anchor.claimsShared(routeConf))return false; // retired stale dmix must not reach a new guest
				if(guest&&trace)std::fprintf(stderr,"menu-audio handoff route=direct retained=0 (Q6ASM dmix retired)\n");
				return true;
			}
			if(!share && !anchor.setExclusive(true)){anchor.close();return false;}
			if(anchor.pending()){anchor.close();return false;}
			refreshRoute();
			if(!share){
				anchor.close();const bool ready=!anchor.route(routeConf)&&routeReady();
				if(ready&&trace)std::fprintf(stderr,"menu-audio handoff route=direct-exclusive retained=0\n");
				return ready;
			}
			if(anchor.route(routeConf)){if(!anchor.ensure(routeConf))return false;}
			else anchor.close();
			const bool ready=routeReady();
			if(ready&&trace)std::fprintf(stderr,"menu-audio handoff route=%s retained=%d\n",anchor.active()?"private-dmix":"direct",anchor.active()?1:0);
			return ready;
		};
		for (;;)
		{
			std::shared_ptr<const Clip> next, warm;
			bool warmRetried = false, guestHold=false, wantShared=false;
			{
				std::unique_lock<std::mutex> l(m);
				if (!pcm) {
					if(anchor.active()||anchor.allowed())cv.wait_for(l,std::chrono::milliseconds(100),[this]{return stop||closeNow||queued||priming;});
					else cv.wait(l,[this]{return stop||closeNow||queued||priming;});
				}
				guestHold=guestAudio;wantShared=guestShared;	// closed: nothing to do
				if (stop) break;
				if(anchor.pending()) {
					l.unlock();closeDev();anchor.close();l.lock();
					cur=format=nullptr;tail=-1;closeAfter=closing=false;
					cv.wait_for(l,std::chrono::milliseconds(50));
					continue;
				}
				if (closeNow)	// a game is starting: the client device closed after its cue
				{
					if (pcm && !cur && tail < 0 && lastCueEnd != Clock::time_point{}) {
						const auto elapsed = millis(Clock::now() - lastCueEnd);
						if (elapsed < TAIL * 10) tail = std::max(1, TAIL - int(elapsed / 10));
					}
					if (pcm && (cur || tail > 0)) closing = true;
					else
					{
						l.unlock();
						closeDev();
						const bool ready=releaseShared(guestHold,wantShared);
						l.lock();
						cur = format = nullptr;
						if(!ready){tail=-1;closeAfter=closing=false;cv.wait_for(l,std::chrono::milliseconds(50));continue;}
						tail = -1; closeAfter = closing = false; closeNow = false;
						cv.notify_all();
						continue;
					}
				}
				// If a fast-exiting game already returned the menu, retain
				// its new work until the preceding release really closed.
				if (!closeNow)
				{
					if (cur && queued) duoQueuedBehindCue = true;
					else {
						// Don't replay old navigation long after the click that
						// currently owns the voice. Cold PCM setup has its own budget.
						if (duoQueuedBehindCue && Clock::now() - queuedAt > std::chrono::milliseconds(160))
							queued.reset();
						next = std::move(queued);
						duoQueuedBehindCue = false;
					}
					warm = std::move(priming);
					warmRetried = primingRetried;
				}
				if (next) {
					closeAfter = closeAfterQueued;
					tail = -1;
					firstRequest = queuedAt;
				}
			}
			if (!next && !cur && tail == 0)
			{
				closeDev();
				tail = -1;
				closeAfter = closing = false;
				bool requested=false;
				{std::lock_guard<std::mutex> l(m);requested=closeNow;guestHold=guestAudio;wantShared=guestShared;}
				if(requested&&!releaseShared(guestHold,wantShared))continue;
				std::lock_guard<std::mutex> l(m);
				if(requested)closeNow = false;
				cv.notify_all();
				continue;
			}
			auto now = Clock::now();
			if (!enabled && !closing)
			{
				closeDev(); if(!guestHold)anchor.close(); cur = format = nullptr; tail = -1;
				continue;
			}
			if ((pcm||anchor.active()) && !closing && (next || now >= routePoll))
			{
				routePoll = now + std::chrono::milliseconds(250);
				if ((pcm&&routeChanged()) || (anchor.active() && (refreshRoute(),!anchor.matches(routeConf))))
				{
					if (trace) std::fprintf(stderr, "menu-audio route-changed\n");
					closeDev();anchor.close();
					// Never replay a partially accepted cue on another output.
					cur = nullptr;
					if (!next && !warm) warm = format;
				}
			}
			// If a live guest's route or suspend quiesced the extra client,
			// never create a new retained owner until the guest is reaped.
			if (!pcm && (next || warm) && !routeReady())
			{
				if (notReadySince == Clock::time_point{}) notReadySince = now;
				std::unique_lock<std::mutex> l(m);
				if (!stop && !closeNow && now - notReadySince < std::chrono::milliseconds(1500))
				{
					// Keep one latest cue, not a backlog. The driver is still
					// probing; don't consume the first request on a null PCM.
					if (next && !queued)
					{
						queued = std::move(next); queuedAt = firstRequest;
						closeAfterQueued = closeAfter;
					}
					if (warm && !priming) { priming = std::move(warm); primingRetried = warmRetried; }
					cv.wait_for(l, std::chrono::milliseconds(40), [this] { return stop || closeNow; });
				}
				else
				{
					notReadySince = {};
					if (trace && !stop && !closeNow)
						std::fprintf(stderr, "menu-audio route-not-ready timeout_ms=1500\n");
				}
				continue;
			}
			notReadySince = {};

			if (next)
			{
				const Clip& c = *next;
				if (pcm && (openRate != c.rate || openCh != c.channels)) closeDev();
				// Keep a sole queued cue off null and away from stale owners.
				const bool first = !pcm || warmOnly;
				if (!pcm && !openDev(c, "first-cue"))
				{
					// A real route replacement may race hw_params. Preserve
					// this not-yet-written cue only within its original budget.
					if ((routeChanged()||anchor.disabled()) && Clock::now() - firstRequest < std::chrono::milliseconds(1500))
					{
						std::lock_guard<std::mutex> l(m);
						if (!stop && !closeNow && !queued)
						{
							queued = std::move(next); queuedAt = firstRequest;
							closeAfterQueued = closeAfter;
						}
					}
					continue;
				}
				{
					std::lock_guard<std::mutex> l(m);
					if (stop || (closeNow && !closing) || !enabled) continue;
					if (queued)
					{
						// hw_params may take almost a second; don't emit a stale
						// click if input already asked for a newer sound.
						if (first) { warmOnly = true; warmUntil = Clock::now() + PRIME_WINDOW; }
						continue;
					}
				}
				format = next;
				markFirst = trace && first;
				warmOnly = false;
				cur = std::move(next);
				at = 0;
				lastSound = now;
			}
			else if (!cur && warm)
			{
				// Resume an already-open but suspended PCM on this worker, not
				// during the user cue. A healthy PCM stays open; explicit menu activity extends its bounded window.
				if (pcm)
				{
					const auto state = snd_pcm_state(pcm);
					if (state == SND_PCM_STATE_SUSPENDED || state == SND_PCM_STATE_XRUN)
					{
						const auto started = std::chrono::steady_clock::now();
						const int rc = snd_pcm_prepare(pcm);
						if (trace) std::fprintf(stderr, "menu-audio wake_prepare_ms=%lld rc=%d\n",
							(long long)millis(std::chrono::steady_clock::now() - started), rc);
						if (rc < 0) closeDev();
					}
					else if (state == SND_PCM_STATE_DISCONNECTED) closeDev();
				}
				if (!pcm)
				{
					{
						std::lock_guard<std::mutex> l(m);
						if (closeNow || stop) continue;
					}
					if (!openDev(*warm, "prime")) {
                        // bananad may publish a different route while hw_params
                        // blocks. Preserve one warm request (not stale audio)
                        // under the same owner/neutral-route wait checks.
                        if (!warmRetried && (routeChanged()||anchor.disabled())) {
                            std::lock_guard<std::mutex> l(m);
                            if (!stop && !closeNow && enabled && duoOwned && !queued && !priming) {
                                priming = std::move(warm);
                                primingRetried = true;
                                if (trace) std::fprintf(stderr, "menu-audio prime-retry route-changed\n");
                            }
                        }
                        continue;
                    }
				}
				format = warm;
				warmOnly = true;
				warmUntil = Clock::now() + PRIME_WINDOW;
			}
			// A prime can finish after the iteration sampled "now"; the
			// deadline is set after open, never shortened by clock setup.
			if (!next && !cur && (warmOnly ? now >= warmUntil : now - lastSound >= QUIET))
			{ closeDev(); if(!guestHold)anchor.close(); continue; }
			if (!pcm) continue;
			// A game may have requested release while ALSA was opening.
			// Before emitting any prime samples, return to the release path.
			if (warmOnly)
			{
				std::lock_guard<std::mutex> l(m);
				if (closeNow || stop) continue;
			}
			// the next 10 ms: the sound's, or silence
			const bool writingCue = bool(cur);
			const int16_t* p = silence.data();
			std::shared_ptr<const Clip> playing;	// keep the samples alive until snd_pcm_writei returns
			snd_pcm_sframes_t frames = (snd_pcm_sframes_t)(silence.size() / openCh);
			if (cur)
			{
				size_t total = cur->pcm.size() / openCh;
				frames = (snd_pcm_sframes_t)std::min<size_t>((size_t)frames, total - at);
				p = cur->pcm.data() + at * openCh;
				if (float g = gain; g < 0.999f)	// (Quiet: the block scaled, the clip itself as it was loaded)
				{
					mixed.resize((size_t)frames * openCh);
					for (size_t i = 0; i < mixed.size(); i++) mixed[i] = (int16_t)(p[i] * g);
					p = mixed.data();
				}
				at += (size_t)frames;
				if (at >= total) {
					playing = std::move(cur);
					lastCueEnd = lastSound = now;
					if (closeAfter || closing) tail = TAIL;
				}
			}
			else if (tail > 0) tail--;
			auto progress = std::chrono::steady_clock::now();
			bool retriedSuspend = false, retriedDuoError = false;
			constexpr auto RELEASE_GRACE = std::chrono::milliseconds(30);
			constexpr auto DUO_STALL = std::chrono::milliseconds(160);
			while (frames > 0)
			{
				snd_pcm_sframes_t w = snd_pcm_writei(pcm, p, (snd_pcm_uframes_t)frames);
				if (w == -EAGAIN || w == 0)
				{
					bool stopping, releasing;
					{ std::lock_guard<std::mutex> l(m); stopping = stop; releasing = closeNow; }
					const auto stalled = std::chrono::steady_clock::now() - progress;
					// Successful writes still play the launch chime and normal tail.
					// Only a no-progress Duo stream yields early to game handoff.
					if (stopping || (stalled >= std::chrono::milliseconds(100) && routeChanged()) ||
					    (releasing && stalled >= RELEASE_GRACE) ||
					    stalled >= DUO_STALL)
					{
						if(trace)std::fprintf(stderr,"menu-audio write-stall_ms=%lld rc=%ld remaining_frames=%ld route=%s\n",
							(long long)millis(stalled),(long)w,(long)frames,anchor.active()?"private-dmix":"direct");
						closeDev(); cur = nullptr; break;
					}
					snd_pcm_wait(pcm, 10);
					continue;
				}
				if (w < 0)
				{
					// Even if recover() returns success, repeated errors without a
					// sample accepted are not progress. Never spin on a failed DSP.
					if (retriedDuoError)
					{
						if(trace)std::fprintf(stderr,"menu-audio repeated-write-error rc=%ld route=%s\n",(long)w,anchor.active()?"private-dmix":"direct");
						closeDev(); cur = nullptr; break;
					}
					retriedDuoError = true;
					if (recoverMenuPcm((int)w, retriedSuspend, [&] {
						const auto started = std::chrono::steady_clock::now();
						const int rc = snd_pcm_prepare(pcm);
						if (trace) std::fprintf(stderr, "menu-audio resume_prepare_ms=%lld rc=%d\n",
							(long long)millis(std::chrono::steady_clock::now() - started), rc);
						return rc;
					},
					                   [&](int e) { return snd_pcm_recover(pcm, e, 1); }) < 0)
					{ closeDev(); cur = nullptr; break; }
					continue;
				}
				retriedSuspend = retriedDuoError = false;
				if (markFirst && writingCue)
				{
					timespec stamp{};
					clock_gettime(CLOCK_MONOTONIC, &stamp);
					std::fprintf(stderr, "menu-audio first-cue accepted_ms=%lld clock_ms=%lld (not speaker latency)\n",
						(long long)millis(std::chrono::steady_clock::now() - firstRequest),
						(long long)stamp.tv_sec * 1000 + stamp.tv_nsec / 1000000);
					markFirst = false;
				}
				frames -= w; p += w * openCh; progress = std::chrono::steady_clock::now();
			}
		}
		closeDev();anchor.close();
#else
		std::unique_lock<std::mutex> l(m);
		for (;;)
		{
			cv.wait(l, [this] { return stop || closeNow || queued; });
			if (stop) break;
			closeNow = false;
			queued.reset();
			cv.notify_all();
		}
#endif
	}
}
