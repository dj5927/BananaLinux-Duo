#!/usr/bin/env python3
"""Never misclassify a Retroid Plus as an RG DS Plus; actual shell/C++ helpers."""
import os,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2]
env={k:v for k,v in os.environ.items() if k!="BANANA_BOARD"}
with tempfile.TemporaryDirectory(prefix="duo-board-id-") as d:
    d=Path(d); cpp=d/"b.cpp"; exe=d/"b"
    cpp.write_text('#include "board.h"\n#include <iostream>\nint main(int argc,char**argv){if(argc!=4)return 2;std::cout<<banana::detectBoard(argv[1],argv[2],argv[3]);}\n')
    subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-Wall","-Wextra","-Werror","-I"+str(root/"ui/src"),str(cpp),"-o",str(exe)],check=True)
    board=d/"board";model=d/"model";cmdline=d/"cmdline";cmdline.write_text("")
    shell=root/"system/rootfs/usr/libexec/banana/board"
    cases=[
      ("duolite","Retroid Pocket Duo Lite","duolite",None),
      ("duolite-plus","Retroid Pocket Duo Lite Plus","duolite-plus",None),
      ("duo","RetroidPocket Duo","duo",None),
      ("duolite-plus","Retroid Pocket Duo Lite Plus","duolite-plus","rgds-plus"),
      ("","Retroid Pocket Duo Lite Plus","",None),
      ("","RetroidPocket Duo","",None),
      ("","Anbernic RG DS Plus","rgds-plus",None),
      ("","Anbernic RG DS","rgds",None),
      ("rgds","Anbernic RG DS","rgds",None),
      ("rgds","Anbernic RG DS","rgds-plus","rgds-plus"),
    ]
    for b,m,want,override in cases:
        board.write_text(b);model.write_bytes(m.encode()+b"\0");e=env if override is None else {**env,"BANANA_BOARD":override}
        paths=list(map(str,(board,model,cmdline)))
        for command in (["sh",str(shell)], [str(exe)]):
            r=subprocess.run(command+paths,env=e,capture_output=True,text=True)
            assert r.returncode==0 and r.stdout.strip()==want,(b,m,want,override,command,r.stdout,r.stderr)
    print(f"PASS {len(cases)} exact board markers and model fallbacks in both shell/C++")
