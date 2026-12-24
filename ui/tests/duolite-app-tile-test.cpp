// Test the actual Library::scan with disposable app markers and card contents.
#include "library.h"
#include "theme.h"
#include "../rnds/RndsRaster.h"
#include <cassert>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>

namespace banana { std::string themedIcon(const std::string&, const std::string& def) { return def; } }
namespace rnds { Bitmap romIcon(const std::string&) { return Bitmap(); } }
extern "C" int stbi_write_png(char const*, int, int, int, const void*, int) { return 0; }
namespace fs = std::filesystem;

int main(int argc, char** argv) {
    assert(argc == 2);
    auto scratch = (fs::path(argv[1]) / "lite-app-tiles.XXXXXX").string();
    if (!mkdtemp(scratch.data())) return 2;
    const fs::path root = scratch, roms = root / "roms", data = root / "data/banana",
                   store = root / "data/store/tiles", config = root / "systems.conf";
    struct Clean { fs::path p; ~Clean() { std::error_code e; fs::remove_all(p, e); } } clean{root};
    auto put = [](const fs::path& path, const std::string& bytes="") {
        fs::create_directories(path.parent_path());
        std::ofstream f(path);
        if (!(f << bytes)) std::exit(2);
    };
    put(root/"activity/Activity.app");
    put(root/"randomizer/Randomizer.app");
    put(root/"retroarch/RetroArch.app");
    put(root/"bshare/Bshare.app");
    put(config,
        "[storeapps]\nname = Apps\next = sh\nflat = yes\nfolder = "+store.string()+"\n"
          "run = /usr/libexec/banana/run-store-app %ROM%\n"
        "[activity]\nname = Activity\next = app\nfolder = "+(root/"activity").string()+"\n"
          "run = /usr/libexec/banana/run-activity %ROM%\n"
        "[randomizer]\nname = Randomizer\next = app\nfolder = "+(root/"randomizer").string()+"\n"
          "run = /usr/libexec/banana/run-randomizer %ROM%\n"
        "[retroarch]\nname = RetroArch\next = app\nfolder = "+(root/"retroarch").string()+"\n"
          "run = /usr/libexec/banana/run-ra-menu %ROM%\n"
        "[bshare]\nname = Bshare\next = app\nfolder = "+(root/"bshare").string()+"\nrun = banana:bshare\n"
        "[files]\nname = Files\nfolder = files\nalways = yes\nrun = banana:files\n"
        "[ports]\nname = Ports\next = sh\nfolder = ports\nflat = yes\nrun = /usr/libexec/banana/run-port %ROM%\n");
    setenv("BANANA_RUN",(root/"run").c_str(),1);
    unsigned cases=0;
    bool card=false;
    for (int pass=0; pass<2; ++pass) {
        if (pass) {
            card=true;
            // Only the managed integrated Peel filename is suppressed. Never
            // edit/delete the user's cards or guess whether custom scripts work.
            put(store/"Peel 3DS (BananaOS).sh","# legacy managed entry");
            put(store/"Peel Custom.sh","# independently installed entry");
            put(store/"An Installed App.sh","# existing app");
            put(roms/"ports/PortMaster.sh","# externally installed manager");
            put(roms/"ports/Game Port.sh","# externally installed port");
            put(root/"sd2/ports/PortMaster.sh","# duplicate from second card");
            put(root/"run/sd2/roms",(root/"sd2").string()+"\n");
        }
        for (const char* board : {"duolite", "rgds", "rgds-plus"}) {
            setenv("BANANA_BOARD",board,1);
            for (bool grouped : {true,false}) {
                banana::Library lib(config.string(),roms.string(),data.string(),(root/"assets").string());
                lib.appsTile=grouped;
                lib.scan();
                unsigned peel=0, pm=0, user=0, custom=0, port=0, activity=0, randomizer=0, ra=0, files=0, bshare=0;
                for (int i=0;i<lib.systemCount();++i) {
                    const auto& sh=lib.shelf(i);
                    for (const auto& g:sh.games) {
                        if (g.rel=="Peel 3DS (BananaOS).sh") {
                            ++peel;
                            assert(g.path=="/usr/share/banana/apps/Peel 3DS (BananaOS).sh");
                        }
                        if (fs::path(g.rel).filename()=="PortMaster.sh") ++pm;
                        user+=g.rel=="An Installed App.sh";
                        custom+=g.rel=="Peel Custom.sh";
                        port+=g.rel=="Game Port.sh";
                        activity+=g.rel=="Activity.app";
                        randomizer+=g.rel=="Randomizer.app";
                        ra+=g.rel=="RetroArch.app";
                        files+=g.rel=="Files.app";
                        bshare+=g.rel=="Bshare.app";
                    }
                }
                assert(peel==(std::string(board)!="duolite"));
                assert(pm==card && user==card && custom==card && port==card);
                assert(activity==1 && randomizer==1 && ra==1 && files==1 && bshare==1);
                ++cases;
            }
        }
    }
    assert(std::ifstream(store/"Peel 3DS (BananaOS).sh").good());
    std::cout << "PASS " << cases << " real Apps scans, no false Peel on Lite; original RG DS/Plus and valid apps/ports intact\n";
}
