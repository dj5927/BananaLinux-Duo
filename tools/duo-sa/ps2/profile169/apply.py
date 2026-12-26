from pathlib import Path
import sys,hashlib
src=Path(sys.argv[1])
def replace(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
p=src/'lite-options.h'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='14a8dbe3ac3f61356f922407bba9464167fe019610fa03edbc702c10931092a6'
s=replace(p.read_text(),'return sys=="ps2" ||','return sys=="ps2" ? 5 :')
s=replace(s,'        if (k=="turbo_speed")','''        if (k=="fast_boot") return v=="true"?"false":v=="false"?"auto":"true";
        if (k=="turbo_speed")''')
s=replace(s,'        if (v=="auto") v=fallback;', '''        if (v=="auto") v=fallback;
        if (std::string(key)=="fast_boot" && (v=="true" || v=="false")) v=v=="true"?"on":"off";''')
s=replace(s,'        return {"turbo_speed",','''        if (index==4) return {"fast_boot","Fast boot","빠른 부팅","auto"};
        return {"turbo_speed",''')
p.write_text(s)
p=src/'settings.cpp'
s=p.read_text()
a=s.index('\n',s.index('df,"ps2.turbo_speed"'))
p.write_text(s[:a]+'''
                add(sec.c_str(),"run",ko ? "빠른 부팅" : "Fast boot",
                    ko ? "다음 실행부터 BIOS 시작 화면을 건너뜁니다." : "Skip the BIOS startup screen on the next launch.",
                    df,"ps2.fast_boot",{automatic,ko ? "켜짐" : "On",ko ? "꺼짐" : "Off"},{"auto","true","false"});'''+s[a:])
p=src/'settings_gamepanel.cpp'
s=p.read_text()
if sys.argv[2]=='lite':
    # Nine rows fit between y=106 and y=382. Use identical pitch for draw, touch and A.
    a=s.index('                if(lx>=16',s.index('            if(gRpgPage==3){\n                int hit=-1;'))
    b=s.index('                if(ly>=COMPACT_FOOTER_Y',a)
    s=s[:a]+'''                const int pitch=gSysId=="ps2"?30:COMPACT_ROW_H;
'''+s[a:b].replace('COMPACT_ROW_H','pitch').replace('pitch<31','pitch<pitch-3')+s[b:]
    s=replace(s,'COMPACT_LIST_Y+gSaRow*COMPACT_ROW_H+12','COMPACT_LIST_Y+gSaRow*(page==3 && gSysId=="ps2"?30:COMPACT_ROW_H)+12')
    a=s.index('            for(int i=0;i<4+options;i++){')
    b=s.index('            compactStandaloneHelp(options?',a)
    s=s[:a]+'''            const int pitch=gSysId=="ps2"?30:COMPACT_ROW_H;
'''+s[a:b].replace('i*COMPACT_ROW_H','i*pitch').replace('608,31);','608,pitch-3);').replace('y+15.5f','y+(pitch-3)*0.5f')+s[b:]
    p.write_text(s)
