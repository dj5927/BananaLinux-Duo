from pathlib import Path
import hashlib
import sys

src=Path(sys.argv[1])/'yabause/src/sndsdl.c'
if hashlib.sha256(src.read_bytes()).hexdigest()!='b5bad34421302cd75a266487b8f4aeea1251bd57cd81a8e8e8c3aed5f1221b3b':
    raise SystemExit('unexpected Pirry SDL source')
s=src.read_text()
a=s.index('   SDL_InitSubSystem(SDL_INIT_AUDIO);',s.index('static int SNDSDLInit_Stretch(void)\n{'))
b=s.index('   audiofmt.freq =',a)
s=s[:a]+'''   /* SDL_OpenAudio starts the subsystem when necessary. The main loop
      already initialized audio. Avoid taking an extra reference on reopen. */
   SDL_zero(audiofmt);
   soundprefill = YABA_STRETCH_PREFILL;
'''+s[b:]
a=s.index('   {\n      SDL_AudioSpec obtained;')
b=s.index('   memset(stereodata16, 0, soundbufsize);',a)
s=s[:a]+'''   /* The producer and fill regulator always use signed 16-bit stereo at
      44100 Hz. With NULL obtained, SDL2 converts to the hardware format. */
   if (SDL_OpenAudio(&audiofmt, NULL) != 0)
   {
      YabSetError(YAB_ERR_SDL, (void *)SDL_GetError());
      return -1;
   }

   if ((stereodata16 = (u16 *)malloc(soundbufsize)) == NULL)
   {
      SDL_CloseAudio();
      return -1;
   }

'''+s[b:]
Path('sndsdl.c').write_text(s)
