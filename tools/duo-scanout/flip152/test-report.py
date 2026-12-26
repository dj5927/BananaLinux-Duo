from report import report
from pathlib import Path
import sys

rows = [line for line in Path(sys.argv[1]).read_text().splitlines() if line.startswith('duo-flip ')]
assert len(rows)==10
for start in (0,5):
    sixty=rows[start:start+4]
    thirty=rows[start+4]
    assert report(sixty)['weighted_display_hz']==60
    assert report([thirty])['weighted_display_hz']==30
    mixed=report([sixty[0],thirty.replace('121','241')])
    assert mixed['weighted_display_hz']==40 and mixed['longest_gap_ms']==33.334
    pause=report([sixty[0],sixty[1].replace('241','265').replace('resets=0','resets=1')])
    assert pause['excluded_intervals_before_last_record']==24 and pause['resets']==1
    for sample in ([],['game log'],[sixty[0]]*2,[sixty[0][:-2]],
                   [thirty.replace('confirmed=121','confirmed=120')],
                   [thirty.replace('30.00','0.00')],[thirty.replace('33.334','11.0')]):
        try:report(sample)
        except ValueError:continue
        raise AssertionError(sample)
print('PASS both engine logs, 60/30 and weighted 40 Hz, pause and invalid inputs')
menu=report([sixty[0], 'duo-frame-break pause',sixty[1], 'duo-frame-break resume',sixty[2],sixty[3]])
assert menu['menu_windows_skipped']==2 and menu['windows']==2
assert menu['excluded_intervals_before_last_record']==240
print('PASS menu and first resumed window omitted')
