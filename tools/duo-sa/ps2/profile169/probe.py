from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
for a,b,c in [(6,7,6),(3,4,3)]:
    if f'row<={a};' not in s:continue
    s=s.replace(f'row<={a};',f'row<={a+1};').replace(f'!=%d)return 13;'%b,f'!={b+1})return 13;').replace(f'!=%d)return 14;'%c,f'!={c+1})return 14;')
    break
else:raise ValueError(p)
p.write_text(s)
# Return to false after three events, making sure button A hits the same row as a touch.
s=p.read_text()
anchor=f'                    if(!pad(Key::DOWN)||settings.testRow()!={b+1})return 13;'
assert s.count(anchor)==1
pitch=30 if b==7 else 34
top=106+b*pitch
test=f'''                    settings.gameRender();
                    if(!save(1,o.headless+"ps2-fast.png"))return 81;
                    if(!pad(Key::A)||settings.testRow()!={b})return 82;
                    if(!touch({top+1})||settings.testRow()!={b})return 83;
                    if(!touch({top+pitch-4})||settings.testRow()!={b})return 84;
                    if(!touch({top+pitch-1})||settings.testRow()!={b})return 85;
                    logf("PASS fast boot geometry");
'''
p.write_text(s.replace(anchor,test+anchor))
