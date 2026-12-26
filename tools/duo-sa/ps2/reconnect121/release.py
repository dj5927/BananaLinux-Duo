from pathlib import Path

p = Path('compose.py')
s = p.read_text()
marker = 'files={}\n'
if s.count(marker) != 1:
    raise ValueError('unexpected composition')
p.write_text(s.replace(marker, '''release=s/'etc/banana/release'
checked(release.read_text()==data['release']+'\\n')
release.write_text('0.8.0.121-beta7\\n')
version=s/'etc/banana/version'
checked(version.read_text()==data['release']+'\\n')
version.write_text(release.read_text())
''' + marker))
