"""Only private temporary regular files. Never run the device updater."""
import hashlib, os, subprocess, sys, tempfile
from pathlib import Path
from unittest.mock import patch
from chunk import copy

cache=Path('/mnt/g/Duo-Front-raw-cache18')
writer='duolite-leaf-root-writer'
scripts=[Path('lite179/qa-ota')/writer,cache/'writer181'/writer]
if len(sys.argv)>1:scripts[1]=Path(sys.argv[1])/writer
shell='''
set -eu
fail(){ echo "$*" >&2;exit 1; }
status(){ echo "$*"; }
hash_of(){ sha256sum "$1"|cut -d' ' -f1; }
uncache(){ :; }
counter=0
private_still_same(){
    counter=$((counter+1))
    if [ "$counter" = 3 ];then
        case "$mode" in
            truncate) truncate -s "$((size-1))" "$source";;
            grow) printf x >> "$source";;
            swap) return 1;;
        esac
    fi
    return 0
}
source=$2
size=$4
mode=$6
exec 9<> "$3"
. "$1"
leaf_copy_verified_root "$source" /proc/self/fd/9 "$size" "$5"
echo FINISHED
'''
with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
    src,dst=[Path(tmp)/x for x in ('src','dst')]
    n=(16<<20)+4096
    data=b'A'*(n-1)+bytes(1)
    digest=hashlib.sha256(data).hexdigest()
    for i,script in enumerate(scripts):
        for mode in ('truncate','grow','swap','normal'):
            src.write_bytes(data)
            dst.write_bytes(bytes(n)+b'SENTINEL')
            p=subprocess.run(['sh','-c',shell,'test',script,src,dst,str(n),digest,mode],capture_output=True,timeout=20)
            result=dst.read_bytes()
            ok=p.returncode==0 and b'FINISHED' in p.stdout
            assert ok==(mode=='normal' or (not i and mode in ('truncate','grow'))),(i,mode,p.stderr)
            if i or mode!='grow':assert result[n:]==b'SENTINEL'
            else:assert result[n:]==b'xENTINEL'
            if i and mode!='normal':assert result[16<<20:n]==bytes(4096)
            if ok:assert result[:n]==data
            print(i,mode,'accepted' if ok else 'refused',result[n:])
    src.write_bytes(b'ABCDEFG')
    dst.write_bytes(b'-------END')
    with src.open('rb') as a,dst.open('r+b') as b:
        def run():copy(a.fileno(),b.fileno(),7,0)
        real=os.pwrite
        with patch('os.pwrite',lambda fd,v,pos:real(fd,v[:2],pos)):run()
        assert dst.read_bytes()==b'ABCDEFGEND'
        for fn,value in [('os.pwrite',0),('os.pwrite',-1),('os.pwrite',8),('os.pread',b'')]:
            with patch(fn,return_value=value):
                try:run()
                except (OSError,EOFError):pass
                else:raise AssertionError(fn)
        with patch('os.fsync',side_effect=OSError('flush')):
            try:run()
            except OSError:pass
            else:raise AssertionError('fsync')
print('PASS exact writes, short writes, short input and flush errors')
