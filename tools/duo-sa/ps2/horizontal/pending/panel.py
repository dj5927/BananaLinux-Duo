"""Apply to a disposable copy of Lite Pad59 or SM Lab77 UI sources."""
from pathlib import Path
import sys
src=Path(sys.argv[1])
p=src/'settings_gamepanel.cpp'
s=p.read_text()
old='if(!ownerPs2Ready && ev.key!=Key::B)return true;'
if s.count(old)!=1:raise ValueError('unexpected PS2 input gate')
s=s.replace(old,'''// Only move the highlight while waiting. Never defer a destructive action.
                const bool navigate=gRpgPage==2 && (ev.key==Key::UP || ev.key==Key::DOWN);
                if(!ownerPs2Ready && ev.key!=Key::B && !navigate)return true;''')
s=s.replace('일시정지 확인 중   B 취소','일시정지 확인 중   ↑↓ 이동   B 취소').replace('Waiting for pause   B cancel','Pausing   Up/Down move   B cancel')
p.write_text(s)
p=src/'main.cpp'
s=p.read_text()
if 'settings.ownerPs2Ready=false;' in s:
    old='''if(!pad(Key::DOWN)||!pad(Key::A)||!settings.ownerPageOpen())return 2;
                    settings.ownerPs2Ready=true;
                    if(!pad(Key::DOWN)||!pad(Key::DOWN)||!pad(Key::A))return 2;'''
    if s.count(old)!=1:raise ValueError('unknown dashboard test')
    s=s.replace(old,'''if(!pad(Key::DOWN)||!pad(Key::RIGHT)||settings.saQuickSlot()!=3||
                       !pad(Key::A)||!settings.ownerPageOpen())return 2;
                    settings.ownerPs2Ready=true;
                    if(!pad(Key::DOWN)||!pad(Key::A))return 2;''')
    p.write_text(s)
elif 'settings.ownerPs2Ready=menu.editorOpen();' in s:
    loop='for(auto reply:{"","BANANA_MENU PAUSE OK 2","BANANA_MENU RESUME OK 1"})'
    before='settings.ownerPs2Ready || !pad(Key::DOWN)||!pad(Key::A)||!settings.ownerPageOpen()'
    after='if(!pad(Key::DOWN)||!pad(Key::DOWN)||!pad(Key::A))return 2;'
    if any(s.count(a)!=1 for a in (loop,before,after)):raise ValueError('unknown evdev test')
    s=s.replace(loop,'settings.ownerPs2Ready=false;if(!pad(Key::DOWN))return 2;\n                    '+loop)
    s=s.replace(before,'settings.ownerPs2Ready || !pad(Key::RIGHT)||settings.saQuickSlot()!=3||!pad(Key::A)||!settings.ownerPageOpen()')
    p.write_text(s.replace(after,'if(!pad(Key::DOWN)||!pad(Key::A))return 2;'))
