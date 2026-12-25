from pathlib import Path
import sys
src=Path(sys.argv[1]).read_text()
before='\n\t\t\tsilence.assign((size_t)(openRate / 100) * openCh, 0);'
if src.count(before)!=1: raise ValueError('unexpected prime path')
src=src.replace(before,before+'''
#if defined(BANANA_SM7750_OWNER_TEST) && !defined(BANANA_MENU_AUDIO_TEST_ROUTE)
            if (latencyUs==40000 && openRate==48000 && openCh==2) {
                // Only the dedicated 48 kHz route. Keep cue samples pending
                // until the first period has been accepted, never sleep here.
                std::array<int16_t,1920> pad{};
                if (snd_pcm_writei(pcm,pad.data(),960)!=960) {
                    closeDev();
                    return false;
                }
            }
#endif''')
Path('sound.cpp').write_text('#include <array>\n'+src)
