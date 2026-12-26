from pathlib import Path
import sys
p=Path(sys.argv[1])/'sound.cpp'
s=p.read_text()
i=s.index('\t\t\t\t// Resume an already-open but suspended PCM')
j=s.index('\t\t\t\tif (!pcm)',i)
block=s[s.index('\t\t\t\tif (pcm)',i):j]
assert block.count('snd_pcm_state(')==1 and block.count('snd_pcm_prepare(')==1
s=s[:i]+s[j:]
key='\t\t\tif (next)\n\t\t\t{\n\t\t\t\tconst Clip& c = *next;'
pos=s.index(key,s.index('notReadySince = {};\n\n'+key))
s=s[:pos]+'''            // A wake notification and the first cue may arrive in one batch.
            // Check PCM before either path, only when resuming an idle voice.
            if (warm && !cur && (!next || frontClient))
            {
'''+block+'''            }
'''+s[pos:]
p.write_text(s)
