"""Apply once to a disposable shared Lab94 UI tree."""
import hashlib
from pathlib import Path
import sys
p=Path(sys.argv[1])/'src/main.cpp'
s=p.read_text()
if hashlib.sha256(s.encode()).hexdigest()!='a523cf1c7c7990b3c19e17ec7e93541601862b3d899d751bf6b5294c14c9a911':
    raise ValueError('expected Lab94 main.cpp')
def change(key,value):
    global s
    if s.count(key)!=1:
        raise ValueError(key)
    s=s.replace(key,value)

change('double dispRetryAt = 0;', 'bool smReturnPending = false;\n    double dispRetryAt = 0;')
key='''} else {
			for (; !disp.open(o.top, err) && openTries < 100;'''
change(key,''' } else if (smGame) {
            // Keep the SM paired modeset. A leased CRTC can still be busy
            // when the child exits. Never sleep through the UI event loop.
            smReturnPending = !disp.open(o.top, err);
            if (smReturnPending) {
                dispRetryAt = nowMs() + 50;
                logf("SM display return pending: %s", err.c_str());
            }
        '''+key)
key='''		if (settingsView.colorsOpen()) disp.setColors(ScreenColors());
		else applyColors("after the game");
		be.invalidate();
		input.open(o.touch, disp.width(), disp.height(), disp.width(0) == disp.width() ? 0 : disp.width(0));'''
change(key,'''        if (!smReturnPending) {
            if (settingsView.colorsOpen()) disp.setColors(ScreenColors());
            else applyColors("after the game");
            input.open(o.touch, disp.width(), disp.height(), disp.width(0) == disp.width() ? 0 : disp.width(0));
        }
        be.invalidate();''')
key='} else if (!duoUiPacing && disp.isOpen()) irisFromGame(disp, be, *ui);'
change(key,'''} else if (smGame && disp.isOpen()) {
            // Render the actual current view, without the legacy black hold
            // and iris. Preserve normal paired presentation on two DSI panels.
            ui->update(nowMs());
            if (settingsView.isOpen()) settingsView.render(); else ui->render();
            be.invalidate();
            showFrame(disp, be, -1);
        } else if (!smGame && !duoUiPacing && disp.isOpen()) irisFromGame(disp, be, *ui);''')
key='else logf("game end: the menu back'
change(key,'''else if (smGame) logf("SM game end: cleanup_ms=%.0f display_pending=%d",gameEnded-ended,int(smReturnPending));
        '''+key)
key='''				if (!duoFreshPending) disp.blank();
				applyColors("the display came back");'''
change(key,'''                if (!duoFreshPending && !smReturnPending) disp.blank();
                if (smReturnPending && settingsView.colorsOpen()) disp.setColors(ScreenColors());
                else applyColors("the display came back");
                if (smReturnPending) {
                    input.open(o.touch, disp.width(), disp.height(), disp.width(0) == disp.width() ? 0 : disp.width(0));
                    if (duoMenuAudio && !quit) sound.prime();
                    smReturnPending = false;
                }''')
change('} else dispRetryAt = now + (duoFreshPending ? 100 : 500);',
       '} else dispRetryAt = nowMs() + (duoFreshPending || smReturnPending ? 100 : 500);')
change('if (input.rescanDue()) input.open(', 'if (!smReturnPending && input.rescanDue()) input.open(')
change('if (duoFreshPending && !disp.isOpen()) {',
       'if ((duoFreshPending || smReturnPending) && !disp.isOpen()) {')
p.write_text(s)
