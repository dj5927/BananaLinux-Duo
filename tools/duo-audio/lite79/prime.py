from pathlib import Path
import sys
src=Path(sys.argv[1]).read_text()
old='\n\t\t\tsilence.assign((size_t)(openRate / 100) * openCh, 0);'
if src.count(old)!=1 or 'const bool frontClient' not in src:raise ValueError('expected Lite route')
src=src.replace(old,old+'''
            if (frontClient && openRate==48000 && openCh==2 &&
                routeConf.find("type pipewire")!=std::string::npos) {
                // One graph period before the first cue on a newly opened PCM.
                std::array<int16_t,1920> preroll{};
                if (snd_pcm_writei(pcm,preroll.data(),960)!=960) {
                    closeDev();
                    return false;
                }
            }
''')
Path('ui/src/sound.cpp').write_text('#include <array>\n'+src)
