from pathlib import Path
import sys
import hashlib,re,shutil,json
root=Path(sys.argv[1]).resolve();d=root/'selected-source'
changed={}
def edit(rel,fn):
 p=d/rel;s=p.read_text();before=hashlib.sha256(p.read_bytes()).hexdigest();new=fn(s);assert s!=new,rel;p.write_text(new);changed[rel]={'before':before,'after':hashlib.sha256(p.read_bytes()).hexdigest()}
def once(s,a,b):
 assert s.count(a)==1,a[:100]
 return s.replace(a,b,1)
def cmake(s):
 s=once(s,'if (NOT NINTENDO_SWITCH)\n\t\t\t# DreamLink enabled','if (FALSE) # Owner-local top-only test: no DreamLink USB hardware.\n\t\t\t# DreamLink enabled')
 a='if(NOT LIBRETRO)\n\ttarget_sources('+chr(36)+'{PROJECT_NAME} PRIVATE\n\t\t\tcore/deps/rcheevos/src/rc_client_raintegration.c'
 s=once(s,a,a.replace('if(NOT LIBRETRO)','if(FALSE) # No external achievement service in the owner test.'))
 return once(s,'target_sources('+chr(36)+'{PROJECT_NAME} PRIVATE core/deps/xbrz/xbrz.cpp)','# xBRZ excluded from selected source')
edit('CMakeLists.txt',cmake)
def resources(s):
 b=s.index('\ncmrc_add_resources(flycast-resources')
 last=s.rindex('\ncmrc_add_resources(flycast-resources')
 assert 'resources/i18n/fr.po' in s[last:] and 'biosfont' not in s[last:]
 return s[:b]+'\n# Owner-local Dreamcast: no embedded flash, BIOS/font/media resources.\n'+s[last:]
edit('resources/resources.cmake',resources)
def fonts(s):
 a=s.index('\tsize_t dataSize;');b=s.index('\tImFontConfig fontConfig;',a)
 s=s[:a]+'''\tImFont *regularFont = io.Fonts->AddFontFromFileTTF("/usr/share/banana/rnds/fonts/PixelifySans-Regular.ttf", fontSize);
\tverify(regularFont != nullptr);
'''+s[b:]
 a=s.index('\tdata = resource::load("fonts/Roboto-Bold.ttf"');b=s.index('\tImFontConfig boldFontConfig;',a)
 s=s[:a]+'''\tboldFont = io.Fonts->AddFontFromFileTTF("/usr/share/banana/rnds/fonts/PixelifySans-Medium.ttf", fontSize);
\tverify(boldFont != nullptr);
'''+s[b:]
 a=s.index('\t// Font Awesome symbols');b=s.index('\t// AddFont() may sync',a)
 return s[:a]+'\t// No unreviewed icon font in this private game test.\n'+s[b:]
edit('core/ui/gui_font.cpp',fonts)
p=d/'core/hw/naomi/naomi_roms_eeprom.h';data=p.read_bytes();assert hashlib.sha256(data).hexdigest()=='aa9a1ef2f82b142f044cdc537c72c3b39fecb9e3696db6ded4dbde158ce57e60'
names=re.findall(rb'static\s+(?:const\s+)?u8\s+(\w+)\s*\[\s*\]',data);assert len(names)==29==len(set(names))
def naomi(s):
 s=once(s,'#include "naomi_roms_eeprom.h"','// No arcade EEPROM dump in Dreamcast-only test.')
 for name in names:
  s,n=re.subn(r'\b'+name.decode()+r'\b','nullptr',s)
  assert n,name
 return s
edit('core/hw/naomi/naomi_roms.cpp',naomi)
changed['core/hw/naomi/naomi_roms_eeprom.h']={'before':hashlib.sha256(data).hexdigest(),'excluded':True};p.unlink()
def vmu(s):
 a=s.index('u8 vmu_default[] = {');b=s.index('};',a)+2
 assert hashlib.sha256(s[a:b].encode()).hexdigest()=='dedcc26080556f168db914dee779af958e5a75d1937f641e09da18c85a6cd416'
 s=s[:a]+'#include "banana-blank-vmu.h"'+s[b:]
 return once(s,'''		uLongf dec_sz = sizeof(flash_data);
		int rv = uncompress(flash_data, &dec_sz, vmu_default, sizeof(vmu_default));

		verify(rv == Z_OK);
		verify(dec_sz == sizeof(flash_data));''','''		verify(flycast_banana::blank_vmu(flash_data, sizeof(flash_data)));''')
edit('core/hw/maple/maple_devs.cpp',vmu)
header=Path(sys.argv[2]).resolve()
dst=d/'core/hw/maple/banana-blank-vmu.h';shutil.copyfile(header,dst);changed[str(dst.relative_to(d))]={'added':hashlib.sha256(dst.read_bytes()).hexdigest()}
def xbrz(s):
 s=once(s,'#include "xbrz/xbrz.h"','// No xBRZ in owner-local selected source.')
 a=s.index('static struct xbrz::ScalerCfg');b=s.index('\nextern const u32 VQMipPoint',a)
 return s[:a]+'''void UpscalexBRZ(int, u32*, u32*, int, int, bool)
{
	throw FlycastException("xBRZ is not admitted in the owner-local test");
}
'''+s[b:]
edit('core/rend/TexCache.cpp',xbrz)
edit('core/ui/gui.cpp',lambda s:once(s,'#include "duo_impl.h"\n#include "duo_platform.h"','#include "banana-top-only-duo.h"'))
stub=d/'core/ui/banana-top-only-duo.h'
stub.write_text('''// SPDX-License-Identifier: GPL-2.0-or-later
// Owner-local top-only: no lower panel, touch bus, brightness or RGDS direct DRM.
#include "duo.h"
namespace duo {
std::atomic<bool> muted{false};
void update(){}
void settingsTab(){ImGui::TextUnformatted("Owner-local top-only test; lower VMU and panel controls disabled.");}
void reset(){}
void publish(int,const unsigned char*){}
void touch(int,int,bool){}
bool read(unsigned*,unsigned&){return false;}
bool enabled(){return false;}
void drmPanel(int,bool){}
int gameConnector(){return 0;}
bool restartRequested(){return false;}
bool readPanel(unsigned*,unsigned&,PanelFrame&){return false;}
bool showing(){return false;}
void platform(){}
void battery(int,int){}
bool nintendo(){return false;}
void menuControls(){}
void drawStateStatus(){}
void gameDim(){}
bool typing(){return false;}
void loginField(const char*,std::string*,char*,size_t){}
}
''');changed[str(stub.relative_to(d))]={'added':hashlib.sha256(stub.read_bytes()).hexdigest()}
p=d/'core/ui/duo_art.h';changed[str(p.relative_to(d))]={'before':hashlib.sha256(p.read_bytes()).hexdigest(),'excluded':True};p.unlink()
(root/'private-transforms-first.json').write_text(json.dumps(changed,indent=2,sort_keys=True)+'\n')
print('First source transforms',len(changed),'file rows')
