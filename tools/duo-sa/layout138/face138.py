"""Apply the Lite built-in controller layout to the emulator process only."""
from pathlib import Path

GUID = "0300bb1b242f00000100000001000000"
DATABASE = Path("/usr/share/banana/portmaster")


def layout(settings):
    value = ""
    try:
        with settings.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                key, sep, choice = line.partition("=")
                if sep and key.strip() == "face_layout":
                    value = choice.strip()
    except OSError:
        pass
    return value if value in ("individual", "xbox") else "nintendo"


def configure(env, settings, database=DATABASE):
    mode = layout(settings)
    if mode == "individual":
        return
    path = database / ("gamecontrollerdb-duolite-xbox.txt" if mode == "xbox"
                       else "gamecontrollerdb-duolite.txt")
    mapping = path.read_text(encoding="ascii").strip()
    if not mapping.startswith(GUID + ",") or len(mapping.splitlines()) != 1:
        raise ValueError("unexpected Lite controller database")
    # SDL loads application databases after its initial mappings. Keep user
    # priority for this device, leaving unrelated external mappings in place.
    others = [line for line in env.get("SDL_GAMECONTROLLERCONFIG", "").splitlines()
              if line.strip() and line.partition(",")[0].strip().lower() != GUID]
    env["SDL_GAMECONTROLLERCONFIG_FILE"] = str(path)
    env["SDL_GAMECONTROLLERCONFIG"] = "\n".join(others + [mapping])
    env["BANANA_FACE_LAYOUT"] = mode
