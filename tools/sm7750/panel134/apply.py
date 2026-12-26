"""Only the shared SM7750 UI with the 131 read-only clock policy."""
from pathlib import Path
import hashlib
import sys

src=Path(sys.argv[1])
p=src/'settings_gamepanel.cpp'
if hashlib.sha256(p.read_bytes()).hexdigest()!='0641a69d324f10a05280d3aa8899cd0bc8c93ac8c0c454326c4c38d6a6277f94':
    raise ValueError('unexpected 131 panel')
if 'const bool allowPerf = !sm7750caps::board' not in (src/'main.cpp').read_text():
    raise ValueError('expected shared read-only UI')
s=p.read_text()
a=s.index('                if(hit>=3){\n                    stepGameOption(hit-3,false);')
b=s.index('            if(gRpgPage==1){',a)
s=s[:a]+'''                stepGameOption(hit,false);
                return G_NONE;
            }
'''+s[b:]
s=s.replace('4+lite_video::count(gSysId)','1+lite_video::count(gSysId)')
s=s.replace('hit==(3+lite_video::count(gSysId))','hit==lite_video::count(gSysId)')
s=s.replace('stepGameOption(gSaRow-3,','stepGameOption(gSaRow,')
a=s.index('            const auto current=getConfValue(data+"/sa-quick.conf",gSysId+".perf","performance");')
b=s.index('            compactStandaloneHeader(',a)
s=s[:a]+s[b:]
a=s.index('            for(int i=0;i<4+options;i++){')
b=s.index('            compactStandaloneHelp(',a)
c=s.index('            gamePanelEnd();return;',b)
body=s[a:b]
body=body.replace('i<4+options','i<=options')
begin=body.index('                std::string title=')
end=body.index('                    auto opt=',begin)
body=body[:begin]+'''                std::string title=ko?"돌아가기":"Back";
                if(!sat && i<options){
'''+body[end:]
body=body.replace('sat && i>=3 && i<=6','sat && i<options').replace('i-3','i').replace('if(i==3)','if(i==0)')
s=s[:a]+body+'''            compactStandaloneHelp(options?
                (ko?"← → 변경   다음 실행부터 적용   클럭은 시스템에서 관리":"Left/Right change   Next launch   System-managed clocks"):
                (ko?"이 게임은 클럭을 시스템에서 관리합니다.":"Clock speeds are managed by the system."));
'''+s[c:]
if '/usr/bin/banana-perf' in s or 'gSaRow-3' in s:
    raise ValueError('unexpected clock path')
p.write_text(s)
