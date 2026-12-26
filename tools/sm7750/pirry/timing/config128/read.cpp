#include "Preference.h"
#include <cstdlib>
#include <cstdio>

int main(int argc, char **argv) {
    if (argc != 2 || !getenv("HOME") || !getenv("BANANA_SATURN_CONFIG")) return 2;
    Preference game(argv[1]);
    const int resolution = game.getInt("Resolution", 0);
    std::printf("%d %d %d %d %d\n", resolution,
                int(game.getBool("frame skip", true)),
                int(game.getBool("Use compute shader", true)),
                int(game.getInt("interlace half", 0) != 0),
                int(game.getIntOnlyGlobal("sound dsp", 0) != 0));
}
