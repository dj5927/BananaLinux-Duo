from pathlib import Path
import hashlib

pins = {'dummy/SDL_bananaownerflip.h': '5f780ee9d19d1ac0e1400668927d687c5d7d9d7c512c5786225058779df3c5d0',
 'dummy/SDL_bananapanels.c': '9507b813ca520be369807c66f94ae5d897be2318038ce7a54dbb520a58b6c7e9',
 'dummy/SDL_bananaportrait.h': '167d7b73360e2f9958e8dfad09db1be32f53be244b56de626cb5d2b146beee5c',
 'dummy/duolite-game-hud.h': '3cc06e5d06562e031573177ac13650e82607065ff9442dec2a99e9b678d00f54',
 'dummy/duolite-neon.h': '2c44e9329d9e2b7c601aaaeeba173664adf35274e66b03bfdf1e391028e0e40c',
 'dummy/saturn-2x.h': 'efd186d86b073d40cbefc9efe34550154b52b7c4f390098fdd0384df6000a025',
 'offscreen/SDL_offscreenopengles.c': 'cc36729646f88d140d1a68426a134fecad6e7884ba7fe7dbf50d0d295310a87a'}
for name, expected in pins.items():
    path = Path("sdl/src/video") / name
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"unexpected panel source {path}")

p=Path("sdl/src/video/dummy/SDL_bananapanels.c")
s=p.read_text()
start='    if (SDL_strcmp(how, "top")'
if s.count(start) != 1:
    raise SystemExit("unexpected BP_Init")
s=s.replace(start,'''    {
        const char *board = SDL_getenv("BANANA_BOARD");
        const char *session = SDL_getenv("BANANA_SM7750_SA_TOP_LEASE");
        const char *upper = SDL_getenv("BANANA_TOP");
        const char *lower = SDL_getenv("BANANA_BOTTOM");
        const char *rotation = SDL_getenv("BANANA_TOP_ROTATION");
        if (!board || (SDL_strcmp(board, "retroid-duo") && SDL_strcmp(board, "retroid-duo-lite-plus")) ||
            !session || SDL_strcmp(session, board) || !upper || SDL_strcmp(upper, "DSI-1") ||
            !lower || SDL_strcmp(lower, "DSI-2") || !rotation || SDL_strcmp(rotation, "270") || !topname ||
            SDL_getenv("BANANA_KYUHACHI_LITE_SESSION") || SDL_getenv("BANANA_DUO_EASYRPG_SESSION") ||
            SDL_getenv("SDL_BANANA_TOP_LOGICAL"))
            return SDL_SetError("SM7750: invalid top panel session");
    }
'''+start).replace("Duo Lite","SM7750")
p.write_text(s)
