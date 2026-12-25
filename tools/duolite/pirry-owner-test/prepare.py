#!/usr/bin/env python3
"""Transform only exact prepared Pirry compile witness into private test source.

Default Buildroot package and public legal/compile witness remain unchanged.
No font, runtime, image, release or source download here.
"""
import hashlib,json,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
PKG=REPO/"buildroot/package/banana-pirry-native"
PREPARED="6e5fd2beffc502415ea9b0f6b47d71b9f4299018239d2933f6fcc44f1952dbb1"
def sha(p):return hashlib.file_digest(p.open("rb"),"sha256").hexdigest()
def need(ok,why):
    if not ok:raise ValueError(why)
def once(s,old,new):
    need(s.count(old)==1,"exact private transformation mismatch: "+old[:80])
    return s.replace(old,new)
def prepare(src):
    src=Path(src).absolute()
    need(src.resolve(strict=True)==src and src.is_dir() and src!=Path("/"),"canonical isolated source required")
    selection=src/"banana-pirry-source-selection.json"
    need(json.loads(selection.read_text())==json.loads((PKG/"pirry-source-lock.json").read_text()),"exact prepared selected source inventory required")
    main=src/"yabause/src/retro_arena/main.cpp"
    need(main.is_file() and not main.is_symlink() and sha(main)==PREPARED,"not exact prepared Pirry compile source")
    old=main.read_text()
    s=old
    # All five swap sites in this pinned source share strict checked owner
    # path, including native menu close and normal game render thread.
    need(s.count("SDL_GL_SwapWindow(wnd);")==5,"unexpected native swap call graph")
    s=s.replace("SDL_GL_SwapWindow(wnd);","banana_pirry_owner::swap(wnd);")
    s=once(s,'#include "RetroAchievements.h"','#include "RetroAchievements.h"\n#include "pirry-owner-test-guard.h"')
    s=once(s,"  _exit(0);","  _exit(banana_pirry_owner::failed.load()?69:0);")
    s=once(s,"  volatile bool banana_compile_only = true;\n  if (banana_compile_only) return 78;",
           '  if (!banana_pirry_owner::allowed()) { fprintf(stderr,"Pirry private owner test requires immutable Lite markers and exact inherited offscreen lease\\n"); return 78; }')
    s=once(s,"  RA_Init();","  /* Private physical test: no RetroAchievements login or network. */")
    s=once(s,"  SDL_ShowCursor(SDL_DISABLE);",
           '  if(SDL_GetNumVideoDisplays()!=1 || dsp.w!=1920 || dsp.h!=1080) { fprintf(stderr,"Pirry private test requires one 1920x1080 logical leased panel\\n"); return 69; }\n  SDL_ShowCursor(SDL_DISABLE);') if s.count("  SDL_ShowCursor(SDL_DISABLE);")==1 else once(s,
           "  SDL_ShowCursor(SDL_DISABLE);\n  //SDL_GL_SetAttribute",
           '  if(SDL_GetNumVideoDisplays()!=1 || dsp.w!=1920 || dsp.h!=1080) { fprintf(stderr,"Pirry private test requires one 1920x1080 logical leased panel\\n"); return 69; }\n  SDL_ShowCursor(SDL_DISABLE);\n  //SDL_GL_SetAttribute')
    s=once(s,"SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 2);","SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 3);")
    a=s.index("#if defined(__PC__)\n  int width = 1280;");b=s.index("#endif",a)+len("#endif")
    s=s[:a]+'''  int width = dsp.w;
  int height = dsp.h;
  wnd = SDL_CreateWindow("Yaba Sanshiro TEST",SDL_WINDOWPOS_CENTERED,SDL_WINDOWPOS_CENTERED,
      width,height,SDL_WINDOW_OPENGL|SDL_WINDOW_SHOWN);
  if(!wnd) { fprintf(stderr,"Pirry private test create window failed: %s\\n",SDL_GetError()); return 69; }'''+s[b:]
    s=once(s,"  SDL_GetWindowSize(wnd,&width,&height);",
           '  SDL_GetWindowSize(wnd,&width,&height);\n  if(width!=1920 || height!=1080) { fprintf(stderr,"Pirry private test window geometry rejected\\n"); return 69; }')
    needle="  inputmng->init(g_keymap_filename);"
    s=once(s,needle,'  const char* actual_gl=(const char*)glGetString(GL_VERSION);\n  if(!actual_gl || strncmp(actual_gl,"OpenGL ES 3",11)) { fprintf(stderr,"Pirry private test requires actual GLES3 context\\n"); return 69; }\n'+needle)
    s=once(s,'''  if (const char *ready = getenv("BANANA_SATURN_READY")) {
    std::ofstream out(ready);
    out << "ready\\n";
  }''','  banana_pirry_owner::active.store(true); // readiness after first verified present')
    s=once(s,"  while(true) {\n    if (SDL_GetTicks() - last_check >= 16) {",
           "  while(true) {\n    if(banana_pirry_owner::failed.load()){ RA_Shutdown(); YabauseDeInit(); GlCleanShutdown(); return 69; }\n    if (SDL_GetTicks() - last_check >= 16) {")
    # GPU savestate restoration is not qualified. Do not restore or write
    # states through either native menu or external quick commands.
    s=once(s,'const char *request = getenv("BANANA_QUICK_REQUEST");','const char *request = nullptr; // test: no quick state')
    s=once(s,"else if(e.type == evSaveState ){","else if(e.type == evSaveState ){ continue; // test: no GPU state writes")
    s=once(s,"else if(e.type == evLoadState ){","else if(e.type == evLoadState ){ continue; // test: no GPU state restores")
    header=main.with_name("pirry-owner-test-guard.h")
    need(not header.exists(),"private guard already staged")
    shutil.copyfile(HERE/header.name,header)
    main.write_text(s)
    out=src/"banana-pirry-owner-test-source.json"
    need(not out.exists(),"private receipt already exists")
    out.write_text(json.dumps({"scope":"private Lite owner test source, no runtime qualification", "base_prepared_main_sha256":PREPARED,
                            "main_sha256":sha(main),"guard_sha256":sha(header),"source_selection_sha256":sha(selection)},sort_keys=True,indent=2)+"\n")
    print("PASS private Pirry exact prepared source transformation",sha(main),sha(header))
if __name__=="__main__":prepare(sys.argv[1])
