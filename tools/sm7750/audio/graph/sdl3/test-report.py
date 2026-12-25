from pathlib import Path
import tempfile,subprocess,sys
script=Path(__file__).resolve().with_name("report.py")
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    good='SDL3 frames=960\nPASS 9600\nPipeWire graph xrun messages: 0\nPipeWire target xrun messages: 0\n'
    for label,row,code in [('clean',good,0),('target',good.replace('target xrun messages: 0','target xrun messages: 1'),1),
                            ('missing',good.split('PipeWire target')[0],1),('underrun',good+'underrun occurred\n',1)]:
        for mode in (0,1):
            (root/f'pair-1-{mode}.log').write_text(row*2)
        p=subprocess.run([sys.executable,'-B',script,'1'],cwd=root,capture_output=True,text=True)
        assert p.returncode==code and not p.stderr,(label,p)
        print('PASS',label)
