"""Offline check of a trusted extracted Lite image. Does not mount or write SD."""
from pathlib import Path
import runpy,sys,tempfile

URL='https://raw.githubusercontent.com/dj5927/BananaLinux-Duo/refs/heads/front/duo-family-20261225/ota/duolite/releases.json'

def require(ok,message):
    if not ok:raise ValueError(message)

def check(root):
    scripts=root/'usr/libexec/banana'
    policy=runpy.run_path(str(scripts/'duolite-leaf-online'))
    wrapper=(scripts/'update-duolite-rgds').read_text()
    require(policy['FEED']==URL and wrapper.splitlines().count('FEED='+URL)==1,'feed mismatch')
    require('.feed-duolite-rgds-public-v1' not in wrapper,'old shell cache')
    policy['exact_url'](URL)
    for bad in [URL.replace('front/duo-family-20261225','beta6-recovery-source'),
                URL.replace('front/duo-family-20261225','main'),
                URL.replace('duolite','duo'),URL+'?test=1']:
        try:policy['exact_url'](bad)
        except ValueError:pass
        else:raise ValueError('unexpected index accepted')
    etc=root/'etc/banana'
    installed=policy['q'].immutable_identity((etc/'private-ota-identity.json').read_bytes())
    for file,key in [('board','board'),('release','release'),('update-family','family')]:
        require((etc/file).read_text()==installed[key]+'\n',file)
    class HTTP:
        calls=0
        def small(self,url,cap):
            require(url==URL and cap>=2,'foreign endpoint')
            self.calls+=1
            return b'[]'
    def refuse(*args):raise RuntimeError('unexpected trust request')
    with tempfile.TemporaryDirectory() as folder:
        updates=Path(folder)
        stale=updates/'.direct-online-recovery-index-v1'
        stale.mkdir()
        (stale/'feed.json').write_bytes(b'old recovery index')
        http=HTTP()
        for pre in ('on','off'):
            client=policy['DirectController'](updates,http,'duolite',installed['release'],pre,refuse)
            fields=client.check()
            require(fields['state']=='none' and fields['channel']=='github','unexpected offer')
            require(client.cache!=stale and (client.cache/'feed.json').read_bytes()==b'[]','cache')
            require((stale/'feed.json').read_bytes()==b'old recovery index','stale cache overwritten')
        require(http.calls==2,'request count')
    print('PASS Lite identity, exact index, foreign refusal, empty feed and cache isolation')
if __name__=='__main__':check(Path(sys.argv[1]).resolve(strict=True))
