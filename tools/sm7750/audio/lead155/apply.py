import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'sound.cpp'
if hashlib.sha256(p.read_bytes()).hexdigest()!='58a780dc5263c70df25e0202bb560951d448336727741173f8491f34cd411495':
    raise ValueError(p)
s=p.read_text()
a=s.index('                // Only the dedicated 48 kHz route.')
b=s.index('                    closeDev();',a)
s=s[:a]+'''                // Keep the cue queued while completing a short nonblocking write.
                if (!prefillStereo(
                        [&](const int16_t* data, unsigned count){return snd_pcm_writei(pcm,data,count);},
                        [&](int timeout){return snd_pcm_wait(pcm,timeout);},
                        cancelling, []{return std::chrono::duration_cast<std::chrono::milliseconds>(
                            Clock::now().time_since_epoch()).count();})) {
'''+s[b:]
(p.parent/'prefill.h').write_bytes(Path(__file__).with_name('prefill.h').read_bytes())
p.write_text('#include "prefill.h"\n'+s)
