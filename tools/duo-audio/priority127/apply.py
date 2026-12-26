from pathlib import Path
import hashlib
import sys

path = Path(sys.argv[1])
if hashlib.sha256(path.read_bytes()).hexdigest() != 'fc0398dc459222fad7a15c2cdb793c7732f297892ff400bd49280971586dadb9':
    raise ValueError('expected Lite 125 sound.cpp')
s = path.read_text()


def once(before, after):
    global s
    if s.count(before) != 1:
        raise ValueError(before)
    s = s.replace(before, after)


once('Clock::time_point lastCueEnd{};', 'Clock::time_point lastCueEnd{}, silenceStall{};')
once('lastCueEnd = {};\n\t\t\t// Never', 'lastCueEnd = {};\n            silenceStall = {};\n\t\t\t// Never')
once('auto progress = std::chrono::steady_clock::now();\n\t\t\tbool retriedSuspend = false, retriedDuoError',
     '''auto progress = silenceStall == Clock::time_point{} ? Clock::now() : silenceStall;
            silenceStall = {};
            bool retriedSuspend = false, retriedDuoError''')
anchor = 'snd_pcm_wait(pcm, 10);\n\t\t\t\t\tcontinue;\n\t\t\t\t}\n\t\t\t\tif (w < 0)'
once(anchor,anchor.replace('snd_pcm_wait(pcm, 10);','''snd_pcm_wait(pcm, 10);
                    // Feed the newly writable space to the user's cue before
                    // retrying silence. Carry the original no-progress clock.
                    if (frontClient && !writingCue && !closing && !closeAfter && tail < 0) {
                        std::lock_guard<std::mutex> lock(m);
                        if (queued && enabled && duoOwned && !stop && !closeNow) {
                            silenceStall = progress;
                            if (trace) std::fprintf(stderr, "menu-audio prioritize-cue\\n");
                            break;
                        }
                    }'''))
once('if (snd_pcm_writei(pcm,preroll.data(),960)!=960) {','''// The pre-roll is silence on a nonblocking stream. A short
                // write or EAGAIN is backpressure, not a failed PCM setup.
                const auto wrote = snd_pcm_writei(pcm,preroll.data(),960);
                if (wrote < 0 && wrote != -EAGAIN) {''')
once('if (closeNow || stop) continue;\n\t\t\t}\n\t\t\t// the next 10 ms',
     'if (closeNow || stop || (frontClient && queued && !closing && tail < 0)) continue;\n\t\t\t}\n\t\t\t// the next 10 ms')
path.write_text(s)
