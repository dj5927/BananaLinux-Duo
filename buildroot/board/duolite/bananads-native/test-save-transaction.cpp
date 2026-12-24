#include <cassert>
#include <filesystem>
#include <fstream>
#include <vector>
#include <string>
#include <fcntl.h>
#include <unistd.h>
static int calls,fail_at;
static bool fail_rename;
static int fsync_fault(int f){ if(++calls==fail_at){errno=EIO;return -1;}return fsync(f);}
static int rename_fault(int a,const char* b,int c,const char* d){if(fail_rename){errno=EIO;return -1;}return renameat(a,b,c,d);}
#define BDS_FSYNC fsync_fault
#define BDS_RENAME rename_fault
#include "duolite-save-transaction.h"
using namespace bananads;
namespace fs=std::filesystem;
static void write_raw(const std::string& p,const std::vector<uint8_t>& b) {
    std::ofstream f(p,std::ios::binary);f.write(reinterpret_cast<const char*>(b.data()),b.size());f.close();assert(f.good());
}
static std::vector<uint8_t> read_raw(const std::string& p) {
    std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),std::istreambuf_iterator<char>()};
}
static int openlock(const std::string& d){int f=open((d+"/"+nds_lock).c_str(),O_CREAT|O_RDWR,0600);assert(f>=3);return f;}
int main() {
    char tmp[]="/tmp/nds-tx-XXXXXX";
    // caller controls TMPDIR for low disk or static QEMU root.
    auto wd=fs::current_path().string();
    std::string patt=wd+"/nds-tx-XXXXXX";std::vector<char> v(patt.begin(),patt.end());v.push_back(0);
    char* p=mkdtemp(v.data());assert(p);std::string root=p; (void)tmp;
    const std::vector<uint8_t> old(512,0x17),next(512,0x28),other(512,0x39);
    for(int hit=0;hit<=6;++hit) {
        std::string d=root+"/"+std::to_string(hit);assert(fs::create_directory(d));auto game=d+"/test.sav";
        write_raw(game,old);int l=openlock(d);
        {
            RawTx tx;std::vector<uint8_t> out;
            assert(tx.begin(game,l,out)==RawRead::valid&&out==old&&tx.arm(512));
            int competing=openlock(d);RawTx second;
            assert(second.begin(game,competing,out)==RawRead::rejected);close(competing);
            calls=0;fail_at=hit;
            assert(tx.commit(next.data(),next.size())==(hit==0));
            if(hit==0) { assert(read_raw(game)==next&&!fs::exists(d+"/"+nds_meta)); }
            else if(hit<=4) { assert(read_raw(game)==old);assert(fs::exists(d+"/"+nds_meta)); }
            else if(hit==5) { assert(read_raw(game)==next&&read_raw(d+"/"+nds_backup)==old&&fs::exists(d+"/"+nds_meta)); }
            else { assert(read_raw(game)==next); } // final cleanup fsync, already durable publication
        }
        close(l);fail_at=0;
    }
    std::string d=root+"/new";assert(fs::create_directory(d));auto game=d+"/test.sav";int l=openlock(d);
    {
        RawTx tx;std::vector<uint8_t> out;assert(tx.begin(game,l,out)==RawRead::missing&&tx.arm(512));
        assert(!fs::exists(game));
        assert(tx.commit(next.data(),next.size())&&read_raw(game)==next);
        write_raw(game,other);assert(!tx.commit(old.data(),old.size())&&read_raw(game)==other);
    }
    close(l);
    std::string e=root+"/rename";assert(fs::create_directory(e));auto g=e+"/save.sav";write_raw(g,old);int k=openlock(e);
    {
        RawTx tx;std::vector<uint8_t> out;assert(tx.begin(g,k,out)==RawRead::valid&&tx.arm(512));
        fail_rename=true;assert(!tx.commit(next.data(),next.size())&&read_raw(g)==old);fail_rename=false;
    }
    close(k);k=openlock(e);
    { RawTx tx;std::vector<uint8_t> out;assert(tx.begin(g,k,out)==RawRead::rejected); }
    close(k);
    fs::remove_all(root);
    puts("native NDS transaction: 6 fsync phases, rename failure, lock exclusion, new save, exact external change and recovery refusal passed");
}
