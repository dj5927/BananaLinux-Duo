"""Read a private Lab29 gzip stream. No mount, media access or formatting."""
import gzip
import hashlib
from pathlib import Path
import runpy
import stat
import struct
import sys


def need(condition, message):
    if not condition:
        raise ValueError(message)


def verify(path, expected, contract):
    need(stat.S_ISREG(path.lstat().st_mode),'regular image only')
    full=hashlib.sha256()
    with gzip.open(path,'rb') as stream:
        def take(size):
            data=stream.read(size)
            need(len(data)==size,'short image')
            full.update(data)
            return data

        def consume(size):
            while size:
                n=min(size,1<<20)
                take(n)
                size-=n

        mbr=take(512)
        need(mbr[510:]==b'\x55\xaa' and mbr[440:444]==struct.pack('<I',0x534d3431),'wrong shared carrier')
        for i,entry in enumerate(contract['PARTS']):
            p=mbr[446+i*16:462+i*16]
            need((p[0],p[4],*struct.unpack_from('<II',p,8))==entry,'partition mismatch')
        consume(7319552*512-512)
        first=take(6144)
        second=take(6144)
        contract['validate_region'](first)
        contract['validate_region'](second)
        need(first==second,'fresh volume backup differs')
        consume(4194304*512-12288)
        need(not any(take(33*512)) and stream.read(1)==b'','unexpected trailer')
    need(full.hexdigest()==expected,'image hash mismatch')
    print('PASS shared MBR, p4 exFAT primary and backup, trailer, gzip CRC and raw digest')


if __name__=='__main__':
    verify(Path(sys.argv[1]),sys.argv[2],runpy.run_path(sys.argv[3]))
