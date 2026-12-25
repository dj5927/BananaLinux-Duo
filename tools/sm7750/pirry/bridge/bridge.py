"""Build on a disposable SM panel copy. No marker, no activation."""
from pathlib import Path
import sys
src=Path(sys.argv[1])/'src'
p=src/'main.cpp'
s=p.read_text()
def edit(a,b,n=1):
    global s
    if s.count(a)!=n: raise SystemExit(f"unexpected count {s.count(a)}: {a}")
    s=s.replace(a,b)
# Remove the synthetic dashboard script from the installable build.
i=s.index('        else if(op=="owner-dashboard-check")')
j=s.index('\t\telse if (op == "gshot")',i)
s=s[:i]+s[j:]
s='#include "sa-owner-controls.h"\n'+s
edit('const bool nativePort=gameSysId=="ports";','''const bool smSaturn=nativeEasy && gameSysId=="saturn" && sm7750caps::board(banana::detectBoard());
        const bool nativePort=gameSysId=="ports";''')
edit('if(nativeControl && paint && !liteEasyRpg)', 'if(nativeControl && paint && !liteEasyRpg && !smSaturn)')
edit('const bool pause=settingsView.rpgPauseRequested();','const bool pause=smSaturn ? settingsView.ownerSaturnPauseRequested() : settingsView.rpgPauseRequested();')
edit('if (!settingsView.rpgKeyEvent(ev,a)) return false;', '''if (!settingsView.rpgKeyEvent(ev,a)) return false;
            if(smSaturn && a!=Settings::G_NONE && !settingsView.ownerSaActionAllowed(a))return true;''')
edit('settingsView.gameNativeMenu(duoMenu.enabled());','''settingsView.gameOwnerExitOnly(smSaturn);
            settingsView.gameNativeMenu(duoMenu.enabled());''')
edit('&& !liteEasyRpg && paint && disp.rpgMenuAvailable()', '&& !liteEasyRpg && !smSaturn && paint && disp.rpgMenuAvailable()')
edit('std::ifstream f(launchStatusPath);','''if(smSaturn) {
                        owner_sa::Status status;
                        if(owner_sa::readStatus(launchStatusPath,status,1000) &&
                           settingsView.ownerSaLaunchStatus(status.phase,status.detail,status.caps))want=true;
                    } else {
                    std::ifstream f(launchStatusPath);''')
edit('settingsView.rpgLaunchStatus(phase,runtime)) want=true;', 'settingsView.rpgLaunchStatus(phase,runtime)) want=true;\n                    }')
edit('if(kairoNoStates && (a==Settings::G_SAVE', '''if(smSaturn && !settingsView.ownerSaActionAllowed(a))a=Settings::G_NONE;
                    if(kairoNoStates && (a==Settings::G_SAVE''',2)
edit('if(smGame) panel=ra && disp.isOpen();','if(smGame) panel=(ra || (nativeEasy && sd.id=="saturn")) && disp.isOpen();')
edit('if (panel && !pspDuoPack && !liteEasyRpg && (nativeRpg', 'if (panel && !smGame && !pspDuoPack && !liteEasyRpg && (nativeRpg')
edit('setenv("BANANA_SM7750_TOP_LEASE",launchBoard.c_str(),1);','''if(sd.id=="saturn") {
                        setenv("BANANA_BOARD",launchBoard.c_str(),1);
                        setenv("BANANA_SM7750_SA_TOP_LEASE",launchBoard.c_str(),1);
                        setenv("BANANA_SATURN_OWNER_TEST_SESSION","sm7750-pirry-owner-test-v1",1);
                        unsetenv("BANANA_SM7750_TOP_LEASE");
                    } else {
                        unsetenv("BANANA_SM7750_SA_TOP_LEASE");
                        setenv("BANANA_SM7750_TOP_LEASE",launchBoard.c_str(),1);
                    }''')
p.write_text(s)
p=src/'sm7750-game-caps.h'
s=p.read_text()
edit('inline bool gameRun(std::string_view system,std::string_view run)\n{','''inline bool gameRun(std::string_view system,std::string_view run)
{
    if(system=="saturn" && run=="/usr/libexec/banana/run-saturn %ROM%") {
        struct stat st{};
        const char* path="/etc/banana/sm7750-pirry-owner-test";
        if(!owner() || lstat(path,&st) || !S_ISREG(st.st_mode) || st.st_uid || st.st_gid ||
           st.st_nlink!=1 || (st.st_mode&07777)!=0644 || st.st_size!=27 ||
           access("/usr/libexec/banana/run-saturn",X_OK)!=0)return false;
        std::ifstream marker(path);
        return std::string(std::istreambuf_iterator<char>(marker),{})=="sm7750-pirry-owner-test-v1\\n";
    }''')
p.write_text(s)
