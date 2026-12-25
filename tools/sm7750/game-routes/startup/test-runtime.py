"""Offline parity check for two trusted SM7750 boot helpers on a Linux build host."""
from pathlib import Path
import os
import runpy
import statistics
import subprocess
import sys
import tempfile
import time

root, old, new = map(lambda p: Path(p).resolve(), sys.argv[1:])
models = runpy.run_path(str(old))['MODELS']
timings = {'original': [], 'candidate': []}
with tempfile.TemporaryDirectory() as d:
    base = Path(d)
    for name in ['usr','lib','lib64']:
        if (root/name).is_dir():
            (base/name).symlink_to((root/name).resolve(), target_is_directory=True)

    def put(name, data):
        path = base/name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            path.unlink()
        path.write_bytes(data)
        path.chmod(0o444)

    def check(name, good, measure=False):
        modes = [('original', old, []), ('candidate', new, ['-S'])]
        if len(timings['original']) % 2:
            modes.reverse()
        for mode, script, extra in modes:
            start = time.monotonic()
            p = subprocess.run(['qemu-aarch64','-L',str(base),str(root/'usr/bin/python3.14'),
                                '-I','-B',*extra,str(script)], capture_output=True, timeout=15)
            ms = (time.monotonic()-start)*1000
            if good:
                assert (p.returncode,p.stdout)==(0,name.encode()+b'\n'), (mode,p.stderr)
            else:
                assert p.returncode==78 and not p.stdout, (mode,p.stderr)
            if measure:
                timings[mode].append(round(ms,1))

    for profile, (model, compatible) in models.items():
        put('etc/banana/board',profile.encode()+b'\n')
        put('sys/firmware/devicetree/base/model',model)
        put('sys/firmware/devicetree/base/compatible',compatible)
        put('proc/self/mountinfo',b'1 0 0:1 / /run rw - tmpfs tmpfs rw\n')
        def carrier(uuid):
            put('proc/cmdline', b'ro banana.sm7750.shared-owner-test=1 efi_pstore.pstore_disable=1 root=PARTUUID='+uuid+b'\n')
            put('run/banana-sm7750-shared-owner-test',b'sm7750-shared-owner-test-v1 '+profile.encode()+b' '+uuid+b'\n')
        carrier(b'534d3431-03')
        for i in range(4):
            check(profile,True,True)
        for bad in (b'42453331-03',b'534D3431-03',b'534d3431-04',b'534d343-03',b'534d3431-03\n'):
            carrier(bad)
            check(profile,False)
        carrier(b'534d3431-03')
        put('sys/firmware/devicetree/base/model',b'unknown\0')
        check(profile,False)
        print('PASS',profile,flush=True)
for mode, values in timings.items():
    print(mode,values,'median ms',statistics.median(values))
