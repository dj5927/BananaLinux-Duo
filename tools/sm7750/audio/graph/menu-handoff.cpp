#include "src/sound.h"
#include "rnds/RndsUI.h"
#include <chrono>
#include <cstdio>
#include <thread>
namespace rnds { ThemeFiles themeFiles; }

int main(int argc, char** argv) {
    if (argc != 2) return 1;
    using namespace std::chrono_literals;
    banana::Sound sound(argv[1],true,true);
    auto cues = [&] {
        sound.prime();
        sound.play("scroll");
        std::this_thread::sleep_for(700ms);
        sound.play("select");
        std::this_thread::sleep_for(700ms);
        sound.release(false);
        return sound.waitReleased(2500);
    };
    if (!cues()) return 2;
    std::puts("RELEASED");
    std::fflush(stdout);
    if (std::getchar() != 'R') return 3;
    return cues() ? 0 : 4;
}
