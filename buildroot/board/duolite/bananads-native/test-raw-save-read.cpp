#include "duolite-raw-save.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>

using namespace bananads;
int main() {
    char temp[]="raw-read-XXXXXX";
    char* dir=mkdtemp(temp); assert(dir);
    std::string path=std::string(dir)+"/game.sav";
    std::vector<uint8_t> b;
    assert(read_raw_save(path,b)==RawRead::missing && b.empty());
    assert(exact_raw_size(RawRead::missing,0,512));
    for(size_t n : {512u,8192u,65536u,131072u,262144u,524288u,1048576u}) {
        FILE* f=fopen(path.c_str(),"wb"); assert(f);
        for(size_t i=0;i<n;++i) assert(fputc(i&255,f)!=EOF);
        assert(fclose(f)==0);
        assert(read_raw_save(path,b)==RawRead::valid && b.size()==n);
        for(size_t i=0;i<n;++i) assert(b[i]==(i&255));
        assert(exact_raw_size(RawRead::valid,n,n));
        assert(!exact_raw_size(RawRead::valid,n,n*2));
    }
    FILE* f=fopen((path+".tmp").c_str(),"wb"); assert(f && fclose(f)==0);
    assert(read_raw_save(path,b)==RawRead::rejected && b.empty());
    assert(unlink((path+".tmp").c_str())==0);
    assert(unlink(path.c_str())==0);
    f=fopen(path.c_str(),"wb"); assert(f && fclose(f)==0);
    assert(read_raw_save(path,b)==RawRead::rejected);
    assert(unlink(path.c_str())==0);
    assert(symlink("missing",path.c_str())==0);
    assert(read_raw_save(path,b)==RawRead::rejected);
    assert(unlink(path.c_str())==0);
    assert(mkdir(path.c_str(),0700)==0);
    assert(read_raw_save(path,b)==RawRead::rejected);
    assert(rmdir(path.c_str())==0);
    assert(rmdir(dir)==0);
    puts("BananaDS exact raw read: seven sizes, mismatch, zero, partial, symlink, directory passed");
}
