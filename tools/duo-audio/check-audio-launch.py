"""Check actual client environment filters without invoking an emulator."""
from pathlib import Path
import ast
import os
import sys

base = Path(sys.argv[1]).resolve(strict=True)/'usr/libexec/banana'
client = '/usr/share/banana/front-audio/client.conf'
for name in ('run-duckstation-lite-test', 'run-gbads-lite'):
    source = (base/name).read_text()
    tree = ast.parse(source)
    assigned, = [node for node in ast.walk(tree) if isinstance(node, ast.Assign)
                 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'env']
    index = source.index('audio=runpy.run_path(')
    snippets = [ast.get_source_segment(source, assigned), 'import runpy',
                source[index:].splitlines()[0], source[index:].splitlines()[1].strip()]
    for path in (client, '', '/tmp/not-front.conf'):
        env = dict(ALSA_CONFIG_PATH=path, PIPEWIRE_REMOTE='invalid',
                   PIPEWIRE_CONFIG_DIR='/tmp', PIPEWIRE_RUNTIME_DIR='/tmp')
        namespace = dict(Path=Path, __file__=str(base/name), os=type('Fixture', (), {'environ':env}))
        exec('\n'.join(snippets), namespace)
        result = namespace['env']
        if path == client:
            assert result['ALSA_CONFIG_PATH'] == client
            assert result['PIPEWIRE_REMOTE'] == 'banana-front'
            assert result['PIPEWIRE_RUNTIME_DIR'] == '/run/banana/front-audio'
            assert result['PIPEWIRE_CONFIG_DIR'] == '/usr/share/pipewire'
        else:
            assert not result.keys() & env.keys()
    print('PASS', name, 'client routing')
source = (base/'run-superdrastic-lite-test').read_text()
compile(source, 'direct', 'exec')
assert 'with audio["direct_pcm"](), device_cgroup(nodes) as group:' in source
print('PASS direct guest reservation before isolated child launch')
