from pathlib import Path
import subprocess as sp
import select


def run(cmd, env, root, t, core=None):
    client = dict(env, ALSA_CONFIG_PATH='/usr/share/banana/front-audio/client.conf')
    menu = cmd(Path('menu-handoff').resolve(), str(root/'usr/share/banana/rnds/sounds'))
    game = cmd(root/'usr/bin/retroarch', '-v', '-c', str(Path('test.cfg').resolve()),
               '-L', str(Path('cue_libretro.so').resolve()), '--max-frames=48')
    if core:
        import nes_tone
        game = nes_tone.command(cmd, root, t, core)
    with (t/'home.log').open('wb') as log, sp.Popen(
            menu, env=client, stdin=sp.PIPE, stdout=sp.PIPE, stderr=log) as ui:
        try:
            if not select.select([ui.stdout], [], [], 10)[0] or ui.stdout.readline().strip() != b'RELEASED':
                raise RuntimeError('menu did not release PCM')
            proc = sp.run(game, env=client, capture_output=True, timeout=18)
            (t/'retroarch.log').write_bytes(proc.stderr)
            proc.check_returncode()
            for text in (b'[ALSA] Initialized PLAYBACK device', b'[Core] Unloading game'):
                if text not in proc.stderr:
                    raise ValueError('RetroArch did not complete playback')
            ui.communicate(b'R', timeout=10)
            if ui.returncode:
                raise RuntimeError('menu failed after game exit')
        finally:
            if ui.poll() is None:
                ui.kill()
                ui.wait()


def verify(buf, blocks):
    if len(blocks) != 5:
        raise ValueError('expected two home cues, one game and two return cues')
    game = blocks[2]
    if len(game) != 9600:
        raise ValueError('incorrect game frame count')
    for i, offset in enumerate(game):
        expected = 6000 if (i//24)%2 else -6000
        if (offset != game[0]+i*2 or abs(buf[offset]-expected)>4 or
                abs(buf[offset+1]+expected//2)>4):
            raise ValueError(('game stereo mismatch', i, buf[offset], buf[offset+1]))
    print('PASS 9600 continuous stereo frames in RetroArch')
    return blocks[:2]+blocks[3:]
