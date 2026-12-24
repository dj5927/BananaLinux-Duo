#!/usr/bin/env python3
"""Compile actual UI shell template expansion; compare argv as raw UTF-8 bytes."""
from pathlib import Path
import subprocess,tempfile,os
repo=Path(__file__).resolve().parents[2]
s=(repo/"ui/src/main.cpp").read_text()
def fn(start):
    a=s.index(start);b=s.index("\n}",a)+2;return s[a:b]
with tempfile.TemporaryDirectory(prefix="korean-launch-") as td:
    d=Path(td);cpp=d/"template.cpp";exe=d/"template"
    cpp.write_text("#include <string>\n#include <iostream>\n"+fn("static std::string shellQuote(")+"\n"+fn("static std::string launchCommand(")+
                   '\nint main(int argc,char**argv){std::cout<<launchCommand(argv[1],argv[2],argv[3]);}\n')
    subprocess.run(["c++","-std=c++17",str(cpp),"-o",str(exe)],check=True)
    capture=d/"capture";capture.write_text('#!/bin/sh\nprintf "%s\\0" "$@"\n');capture.chmod(0o755)
    for path in ("한글 게임 [CD 1].cue","한글 폴더/게임 '판 %SYSTEM% %ROM%.zip","한글 기록.nes","게임 ; $(touch NOT_CREATED).fds"):
        rom=str(d/path);system="pc98"
        cmd=subprocess.check_output([exe,f"'{capture}' %ROM% %SYSTEM% %ROM%",rom,system])
        actual=subprocess.check_output(["sh","-c",cmd],cwd=d)
        expected=b"\0".join([os.fsencode(rom),os.fsencode(system),os.fsencode(rom),b""])
        assert actual==expected,(actual,expected)
        assert not (d/"NOT_CREATED").exists()
print("PASS real UI Korean filenames, quoted apostrophe/space and literal template tokens preserved")
