// RG DS-based Duo Lite menu PCM lifecycle through the production Sound entry points.
#include "../src/sound.h"
#include "../src/duolite_shared_audio.h"
#include "../rnds/RndsUI.h"
#include <alsa/asoundlib.h>
#include <cassert>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <thread>
#include <iostream>

using namespace std::chrono_literals;
using Time = std::chrono::steady_clock;
namespace rnds { ThemeFiles themeFiles; }
std::atomic<int> opens{0}, configs{0}, drops{0}, closes{0}, prepares{0}, pcmState{SND_PCM_STATE_PREPARED};
std::atomic<int> nScroll{0}, nSelect{0}, nStale{0}, delayConfig{700}, delayClose{0};
std::atomic<bool> failWrites{false};
std::atomic<int> nSilent{0};
std::atomic<int> nReady{0}, nInsert{0}, nFav{0}, nMixed{0};
int snd_pcm_open(snd_pcm_t** p, const char*, int, int)
{
    *p = new snd_pcm_t{0}; ++opens; return 0;
}
int snd_pcm_set_params(snd_pcm_t* p, int, int, unsigned ch, unsigned rate, int, unsigned)
{
    assert(ch == 2 && rate == 48000);
    p->channels = ch;
    ++configs;
    std::this_thread::sleep_for(std::chrono::milliseconds(delayConfig.load()));
    return 0;
}
int snd_config_update_free_global() { return 0; }
int snd_pcm_state(snd_pcm_t*) { return pcmState; }
int snd_pcm_prepare(snd_pcm_t*) { pcmState = SND_PCM_STATE_PREPARED; ++prepares; return 0; }
int snd_pcm_drop(snd_pcm_t*) { ++drops; return 0; }
int snd_pcm_hw_free(snd_pcm_t*) { return 0; }
int snd_pcm_close(snd_pcm_t* p)
{
    std::this_thread::sleep_for(std::chrono::milliseconds(delayClose.load()));
    delete p; ++closes; return 0;
}
int snd_pcm_wait(snd_pcm_t*, int ms) { std::this_thread::sleep_for(std::chrono::milliseconds(ms)); return 0; }
int snd_pcm_recover(snd_pcm_t*, int rc, int) { return rc; }
snd_pcm_sframes_t snd_pcm_writei(snd_pcm_t* p, const void* bytes, snd_pcm_uframes_t frames)
{
    if (failWrites) return -EAGAIN;
    const auto* samples = static_cast<const int16_t*>(bytes);
    bool silent = true;
    for (size_t i=0; i<frames*p->channels; ++i)
    {
        if(samples[i]) silent = false;
        if(samples[i] == 1111) ++nScroll;
        if(samples[i] == 2222) ++nSelect;
        if(samples[i] == 3333) ++nStale;
        if(samples[i] == 4444) ++nReady;
        if(samples[i] == 5555) ++nInsert;
        if(samples[i] == 6666) ++nFav;
        if(samples[i] > 6666) ++nMixed;
    }
    if (silent) ++nSilent;
    std::this_thread::sleep_for(4ms);
    return frames;
}
template <typename Predicate> static void await(Predicate predicate)
{
    const auto deadline = Time::now() + 4s;
    while (!predicate() && Time::now() < deadline) std::this_thread::sleep_for(2ms);
    assert(predicate());
}
static void route(const std::string& output)
{
    std::ofstream f(BANANA_MENU_AUDIO_TEST_ROUTE ".new");
    f << "pcm.!default { type asym playback.pcm \"" << output << "\" capture.pcm \"null\" }\n";
    f.close();
    std::filesystem::rename(BANANA_MENU_AUDIO_TEST_ROUTE ".new", BANANA_MENU_AUDIO_TEST_ROUTE);
}
static void wav(const std::filesystem::path& path, int channels, int rate, int val, int ms=20)
{
    const unsigned frames = rate*ms/1000, bytes = frames*channels*2;
    std::ofstream f(path, std::ios::binary);
    auto w = [&](uint32_t n, int count) { while (count--) { f.put((char)n); n >>= 8; } };
    f.write("RIFF",4); w(36+bytes,4); f.write("WAVEfmt ",8); w(16,4);
    w(1,2); w(channels,2); w(rate,4); w(rate*channels*2,4); w(channels*2,2); w(16,2);
    f.write("data",4); w(bytes,4);
    for(unsigned i=0; i<frames*channels; ++i) w(val,2);
}
int main(int argc, char** argv)
{
    assert(argc == 2);
    assert(!banana::DuoSharedAnchor::transportSupported());
    assert(!banana::DuoSharedAnchor::allowed());
    assert(banana::DuoSharedAnchor::claimsShared("# banana-duolite-shared-owner-test-v1\n"));
    std::filesystem::path dir(argv[1]);
    wav(dir/"scroll.wav", 1, 44100, 1111);
    wav(dir/"select.wav", 2, 48000, 2222);
    wav(dir/"notify.wav", 1, 48000, 3333);
    {
        // Actual production transport must refuse even a stale old
        // shared header; no PCM open or guest handoff while it remains.
        std::ofstream f(BANANA_MENU_AUDIO_TEST_ROUTE);
        f << "# banana-duolite-shared-owner-test-v1\n"
             "pcm.!default { type asym playback.pcm \"banana_lite_shared\" capture.pcm \"null\" }\n";
        f.close();
        banana::Sound retired(dir.string(),true,true);
        retired.prime();
        retired.play("select");
        std::this_thread::sleep_for(150ms);
        assert(opens==0);
        retired.releaseForGuest(false,false);
        assert(!retired.waitReleased(150));
        route("hw:0,0");
        assert(retired.waitReleased(1500));
        assert(opens==0);
        std::cout << "PASS stale retired dmix cannot open or ACK guest until direct route published\n";
    }
    route("null");
    banana::Sound sound(dir.string(), true, true);
    sound.prime();
    sound.play("scroll");
    std::this_thread::sleep_for(130ms);
    assert(opens == 0);
    route("hw:0,0");
    await([] { return configs == 1; });
    auto t = Time::now();
    sound.play("select");
    assert(Time::now() - t < 150ms);
    await([] { return nSelect > 0; });
    assert(nScroll == 0 && opens == 1);
    std::cout << "PASS startup null is not played; latest cue wins without UI blocked by 700ms setup\n";

    sound.play("scroll");
    await([] { return nScroll > 0; });
    assert(opens == 1);
    route("hw:0,0"); // atomically replaced file, identical effective route
    std::this_thread::sleep_for(330ms);
    assert(opens == 1 && closes == 0);
    std::cout << "PASS one PCM for mono/stereo and identical startup route rewrites\n";

    pcmState = SND_PCM_STATE_SUSPENDED;
    sound.prime();
    await([] { return prepares == 1; });
    assert(opens == 1);
    delayConfig = 15;
    route("hw:0,1");
    await([] { return configs == 2; });
    const auto selectBefore = nSelect.load();
    sound.play("select");
    await([&] { return nSelect > selectBefore; });
    assert(opens == 2 && closes == 1);
    std::cout << "PASS suspend recovery and real route re-prime without duplicate audio\n";

    sound.release();
    assert(closes == 2);
    delayConfig = 700;
    delayClose = 300;
    sound.prime();
    sound.play("notify");
    await([] { return configs == 3; });
    t = Time::now();
    sound.release(false);
    assert(Time::now() - t < 150ms);
    await([] { return drops == 3; });
    t = Time::now();
    sound.play("select"); // close in progress, do not block or reopen.
    assert(Time::now() - t < 150ms);
    await([] { return closes == 3; });
    assert(nStale == 0 && opens == 3);
    std::cout << "PASS handoff cancels stale setup cue; queue never waits for 300ms close\n";

    delayConfig = 15; delayClose = 0;
    sound.prime();
    await([] { return configs == 4; });
    failWrites = true;
    sound.release();
    assert(closes == 4 && opens == closes);
    std::cout << "PASS no-progress handoff closes PCM, no outstanding stream\n";

    failWrites = false;
    delayClose = 300;
    delayConfig = 700;
    sound.prime();
    await([] { return configs == 5; });
    sound.release(false); // A short failed launch immediately gives the menu back.
    await([] { return drops == 5; });
    int silentBefore = nSilent;
    sound.prime();
    await([] { return configs == 6; });
    assert(closes == 5); // no competing PCM until the predecessor really closed
    await([&] { return nSilent > silentBefore; });
    int cueBefore = nSelect;
    t = Time::now();
    sound.play("select");
    await([&] { return nSelect > cueBefore; });
    assert(Time::now() - t < 175ms);
    assert(configs == 6);
    std::cout << "PASS fast game return reclaims only after pending close; first warm cue avoids the 700ms setup\n";
    delayClose = 0;
    sound.release();
    assert(closes == opens);

    // Negative control: no advance prime after a cold setup means the
    // injected delay cannot be removed just by moving play() to a thread.
    banana::Sound cold(dir.string(), true, false);
    cueBefore = nSelect;
    t = Time::now();
    cold.play("select");
    assert(Time::now() - t < 150ms);
    await([&] { return nSelect > cueBefore; });
    assert(Time::now() - t >= 650ms);
    std::cout << "PASS unprimed cold control still waits for injected setup without blocking play()\n";
    cold.release();

    delayConfig=15;
    wav(dir/"ready.wav",2,48000,4444,140);
    wav(dir/"insert.wav",2,48000,5555,120);
    wav(dir/"fav.wav",2,48000,6666,35);
    {
        banana::Sound menu(dir.string(), true, false);
        menu.prime();
        const int orig = opens;
        await([&] { return opens > orig; });
        menu.playAnimation("ready");
        menu.play("ready"); // one physical action reaches both paths
        menu.playAnimation("insert");
        await([] { return nReady > 0; });
        int silent = nSilent;
        menu.release(); // during the full primary cue, not before its tail
        assert(nReady==48000*14/100*2 && nInsert==0 && nMixed==0);
        assert(nSilent > silent && opens == closes);
        std::cout << "PASS one full launch cue without mix/restart; release drains its bounded tail\n";
        menu.prime();
        await([&] { return opens > closes; });
        menu.playAnimation("fav");
        await([] { return nFav > 0; });
        std::this_thread::sleep_for(220ms);
        assert(opens == closes+1); // ordinary engine cue did not close/reopen
        std::cout << "PASS ordinary engine/navigation cues keep the warmed PCM\n";
    }
    {
        // The real log has 1.4-1.6 second close. A 500 ms wait is
        // not permission to start the other owner. Test the exact
        // production acknowledgment, not a synthetic time estimate.
        banana::Sound menu(dir.string(),true,false);
        const int before = opens.load();
        menu.prime();
        await([&] { return opens>before; });
        delayClose=1500;
        menu.release(false);
        assert(!menu.waitReleased(500));
        assert(opens > closes);
        menu.play("scroll"); // cannot open or write from revoked menu
        assert(menu.waitReleased(3000));
        assert(opens==closes);
        delayClose=0;
        std::cout << "PASS actual close receipt gates game owner across injected 1500ms close\n";
    }
    // A real route transition while the cold prime is executing used
    // to lose the only request, pushing expensive setup to first input.
    {
        delayConfig=300;
        const int cfgBefore=configs.load(), silentBefore=nSilent.load();
        banana::Sound menu(dir.string(),true,false);
        menu.prime();
        await([&] { return configs==cfgBefore+1; });
        route("hw:0,0");
        await([&] { return configs==cfgBefore+2; });
        await([&] { return nSilent>silentBefore; });
        const int cueBefore=nSelect.load();
        auto started=Time::now();
        menu.play("select");
        await([&] { return nSelect>cueBefore; });
        assert(Time::now()-started<175ms && configs==cfgBefore+2);
        menu.release();
        assert(opens==closes);
        std::cout << "PASS route change during cold prime retries once before first cue\n";
    }
    delayConfig=15;
    rnds::themeFiles.sounds["ready"]="off";
    {
        banana::Sound alternative(dir.string(), true, false);
        alternative.playAnimation("insert");
        await([] { return nInsert > 0; });
        alternative.release();
        assert(nMixed==0 && nInsert==48000*12/100*2);
        std::cout << "PASS themes with ready disabled retain their one insert fallback\n";
    }
}

int snd_pcm_type(snd_pcm_t*) { return SND_PCM_TYPE_DMIX; }
int snd_pcm_get_params(snd_pcm_t*,snd_pcm_uframes_t* b,snd_pcm_uframes_t* p) { *b=2880;*p=960;return 0; }
