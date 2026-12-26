from pathlib import Path
import hashlib
import sys

def update(s):
    def replace(before,after,count=1):
        nonlocal s
        if s.count(before)!=count:
            raise ValueError(before)
        s=s.replace(before,after)

    replace('class DirectHTTP(HTTP):\n    archive_limit = F.feed.MAX_ARCHIVE',
            Path(__file__).with_name('retry.py').read_text().rstrip())
    replace('with self.request(url,have) as response:', 'with remote(self.request,url,have) as response:')
    replace('b=response.read(min(256*1024,total-have))','b=remote(response.read,min(256*1024,total-have))')
    replace('need(b,"download stopped before signed size")',
            'if not b:raise InterruptedTransfer("download stopped before signed size")')
    replace('need(response.read(1)==b""', 'need(remote(response.read,1)==b""')
    replace('with self.request(url) as response:', 'with remote(self.request,url) as response:')
    replace('data=response.read(limit+1)', 'data=remote(response.read,limit+1)')
    replace('        pre="on"','        pre="on";korean=True')
    replace('                if line.partition("=")[0].strip()=="update_prerelease":',
            '''                if line.partition("=")[0].strip()=="language":korean=line.partition("=")[2].strip()=="ko"
                if line.partition("=")[0].strip()=="update_prerelease":''')
    replace('subprocess.SubprocessError):\n                    controller.save_check',
            'subprocess.SubprocessError) as error:\n                    controller.save_check')
    replace('"error":"Signed GitHub update check failed"', '"error":describe_failure(error,korean)')
    replace('''subprocess.SubprocessError):
                    atomic(DL,b"failed: signed GitHub download refused\\n");raise''',
            '''subprocess.SubprocessError) as error:
                    atomic(DL,("failed: "+describe_failure(error,korean)+"\\n").encode());raise''')
    compile(s,'duolite-leaf-online','exec')
    return s

if __name__=='__main__':
    path=Path(sys.argv[1])
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!='106aad4bb3a2d23bcc8b85b0b935007940f8c956c2d14641e21de08fe93cb6f0':
        raise ValueError('expected 129 client in scratch tree')
    path.write_text(update(path.read_text()))
