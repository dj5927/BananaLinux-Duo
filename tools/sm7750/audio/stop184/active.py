"""End generation 1 via the owner's event, leaving a sentinel in its queue."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
for old,new in [
    ('entered, resume = Event(), Event()', 'entered, resume, halt = Event(), Event(), Event()'),
    ('                    return not gen','''                    if gen:
                        halt.set()
                    return True'''),
    ('acquire,nodes=FakeNodes,inspect=inspect)', 'acquire,nodes=FakeNodes,inspect=inspect,stop=halt)'),
    ('        self.assertEqual(len(children),4)', '        self.assertTrue(halt.is_set())\n        self.assertEqual(len(children),4)')]:
    if s.count(old)!=1:raise ValueError(old)
    s=s.replace(old,new)
p.write_text(s)
