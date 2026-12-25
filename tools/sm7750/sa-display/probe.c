#include <stdio.h>
#include <string.h>
#include "SDL.h"
int main(int argc, char **argv) {
    if (argc != 2) return 2;
    if (SDL_Init(SDL_INIT_VIDEO) == 0) {
        SDL_Quit();
        return 3;
    }
    puts(SDL_GetError());
    return strstr(SDL_GetError(), argv[1]) ? 0 : 4;
}
