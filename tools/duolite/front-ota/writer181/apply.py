from pathlib import Path
import hashlib,sys,subprocess
here=Path(__file__).resolve().parent
src,out=map(Path,sys.argv[1:])
def read(name,pin):
    data=(src/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=pin:raise ValueError(name)
    return data.decode()
def save(name,text):
    subprocess.run(['sh','-n'],input=text.encode(),check=True)
    dst=out/name
    with dst.open('x') as stream:stream.write(text)
    dst.chmod((src/name).stat().st_mode&0o777)
writer='duolite-leaf-root-writer'
main='update-duolite-rgds'
s=read(writer,'a6b6fc0b75ded12492964af66cee5ef4e258723fb100540299a895ef47426e4b')
line,=[l for l in s.splitlines() if l.strip().startswith('dd if=')]
copy='''        python3 -I -B -S - "$_leaf_src" "$_leaf_dst" "$_leaf_size" "$_leaf_i" <<'CHUNK181' || fail "incomplete inactive root chunk"
'''+(here/'chunk.py').read_text()+'CHUNK181'
out.mkdir()
save(writer,s.replace(line,copy))
s=read(main,'b39b6ade202ede4d6be2596549a3cba4864a68dea87fdecb4afa7acdef388544')
a=s.index('    if [ "$LEAF_LOCAL" = 1 ]; then',s.index('    duolite_invalidate "$TO"'))
b=s.index('    fi\n',a)+len('    fi\n')
assert 'dd if=' in s[a:b] and 'leaf_copy_verified_root' in s[a:b]
save(main,s[:a]+'''    . /usr/libexec/banana/duolite-leaf-root-writer
    leaf_copy_verified_root "$DIR/rootfs.squashfs" "$WRITETO" "$SIZE" "$ROOT_HASH"
'''+s[b:])
