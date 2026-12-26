import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'sound.cpp'
if hashlib.sha256(p.read_bytes()).hexdigest()!='1b0a4a6be7fa9983dd303db01c8f51d24ea763c448ac365fda3121cbef271bc0':
    raise ValueError(p)
s=p.read_text()
a=s.index('                std::array<int16_t,1920> preroll{};')
b=s.index('                    closeDev();',a)
s=s[:a]+'''                // A temporary short write must not truncate the lead. If the
                // budget expires keep the PCM for the normal cue writer.
                bool fatal=false, attempted=false;
                const bool filled=prefillStereo(
                    [&](const int16_t *samples,unsigned count){
                        attempted=true;
                        auto rc=snd_pcm_writei(pcm,samples,count);
                        fatal=(rc<0 && rc!=-EAGAIN && rc!=-EINTR) || rc>long(count);
                        return rc;
                    },
                    [&](int ms){
                        int rc=snd_pcm_wait(pcm,ms);
                        fatal=rc<0 && rc!=-EAGAIN && rc!=-EINTR;
                        return rc;
                    },[&]{
                        std::lock_guard<std::mutex> lock(m);
                        return stop || closeNow || !enabled || (attempted && bool(queued));
                    },[]{
                        return std::chrono::duration_cast<std::chrono::milliseconds>(
                            Clock::now().time_since_epoch()).count();
                    });
                if (!filled && (fatal || cancelling())) {
'''+s[b:]
header=Path(__file__).resolve().parents[2]/'sm7750/audio/lead155/prefill.h'
(p.parent/'prefill.h').write_bytes(header.read_bytes())
p.write_text('#include "prefill.h"\n'+s)
