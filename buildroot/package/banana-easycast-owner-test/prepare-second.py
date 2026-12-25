from pathlib import Path
import sys
import hashlib,json
root=Path(sys.argv[1]).resolve();d=root/'selected-source'
changed={}
def edit(rel,fn):
 p=d/rel;s=p.read_text();before=hashlib.sha256(p.read_bytes()).hexdigest();new=fn(s);assert s!=new,rel;p.write_text(new);changed[rel]={'before':before,'after':hashlib.sha256(p.read_bytes()).hexdigest()}
def once(s,a,b):
 assert s.count(a)==1,a[:100]
 return s.replace(a,b,1)
overrides='''		config::UseReios.override(false);
		config::NetworkEnable.override(false);
		config::GGPOEnable.override(false);
		config::EmulateBBA.override(false);
		config::NetworkOutput.override(false);
		config::EnableAchievements.override(false);
		config::TextureUpscale.override(1);
'''
def emu(s):
 s=once(s,'\t\tsetPlatform(getGamePlatform(settings.content.fileName));','''		const int banana_platform=getGamePlatform(settings.content.fileName);
		const std::string banana_ext=get_file_extension(settings.content.path);
		if (banana_platform != DC_PLATFORM_DREAMCAST || settings.content.path.empty() ||
		    (banana_ext!="cdi" && banana_ext!="gdi" && banana_ext!="chd" && banana_ext!="cue"))
			throw FlycastException("Owner-local test: Dreamcast disc media only");
		setPlatform(banana_platform);''')
 s=once(s,'\t\tconfig::Settings::instance().load(false);\n\t\tdc_reset(true);','\t\tconfig::Settings::instance().load(false);\n'+overrides+'\t\tdc_reset(true);')
 a=s.index('\t\tif (settings.platform.isConsole())',s.index('const int banana_platform'));b=s.index('\t\telse if (settings.platform.isArcade())',a)
 assert 'nvmem::loadHle()' in s[a:b]
 s=s[:a]+'''		if (settings.platform.isConsole())
		{
			if (!gdr::initDrive(settings.content.path))
				throw FlycastException("Dreamcast disc could not be loaded");
			loadGameSpecificSettings();
			config::UseReios.override(false);
			if (!nvmem::loadFiles())
				throw FlycastException("Owner-local test requires your real Dreamcast BIOS and flash");
			if (progress)
				progress->progress=1.0f;
		}
'''+s[b:]
 return once(s,'\t\tloadGameSpecificSettings();\n\t\tNetworkHandshake::init();','\t\tloadGameSpecificSettings();\n'+overrides+'\t\tNetworkHandshake::init();')
edit('core/emulator.cpp',emu)
def sdl(s):
 a=s.index('#elif defined(__linux__)\n    // Enable HiDPI',s.index('bool sdl_recreate_window'))
 b=s.index('#endif',a)
 assert 'popen(' in s[a:b]
 s=s[:a]+'#elif defined(__linux__)\n    hdpiScaling = 1.f;\n'+s[b:]
 a=s.index('#if !defined(GLES)\n\tflags |= SDL_WINDOW_RESIZABLE',s.index('bool sdl_recreate_window'));b=s.index('\n\twindow = SDL_CreateWindow',a)
 return s[:a]+'''	// Strict SDL2 offscreen logical canvas; inherited DSI-1 only.
	flags = SDL_WINDOW_OPENGL;
	windowPos.x = 0; windowPos.y = 0; windowPos.w = 1920; windowPos.h = 1080;
	hdpiScaling = 1.f;
'''+s[b:]
edit('core/sdl/sdl.cpp',sdl)
def wsi(s):
 s=once(s,'SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 2);','SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 3);')
 return once(s,'\tSDL_GL_SwapWindow((SDL_Window *)window);\n\ttiming.record(start);','''	SDL_ClearError();
	SDL_GL_SwapWindow((SDL_Window *)window);
	const char *present_error=SDL_GetError();
	if (present_error && *present_error)
		throw FlycastException(std::string("Owner-local top presentation failed: ")+present_error);
	timing.record(start);''')
edit('core/wsi/sdl.cpp',wsi)
def main(s):
 s=once(s,'#include <csignal>','#include <csignal>\n#include <fcntl.h>\n#include <sys/stat.h>\n#include <sys/statvfs.h>\n#include <cstring>')
 marker='''static bool banana_marker(const char *path,const char *bytes)
{
	int fd=open(path,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
	if (fd<0) return false;
	struct stat st{};
	char b[128];
	ssize_t n=read(fd,b,sizeof b);
	bool ok=fstat(fd,&st)==0 && S_ISREG(st.st_mode) && st.st_uid==0 && st.st_gid==0 &&
	    (st.st_mode&07777)==0644 && n==(ssize_t)strlen(bytes) && !memcmp(b,bytes,n);
	close(fd);
	return ok;
}
static bool banana_env(const char *key,const char *expected)
{
	const char *v=getenv(key);return v && !strcmp(v,expected);
}
static bool banana_private_top(int argc,char **argv)
{
	struct statvfs v{};
	struct stat marker{};
	if (argc!=2 || strncmp(argv[1],"/data/roms/dreamcast/",strlen("/data/roms/dreamcast/"))!=0 ||
	    statvfs("/",&v)!=0 || !(v.f_flag&ST_RDONLY) ||
	    !banana_marker("/etc/banana/board","duolite\\n") ||
	    !banana_marker("/etc/banana/owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\\n") ||
	    !banana_marker("/etc/banana/duolite-flycast-sa-owner-test","duolite-easycast-sa-top-owner-test-v1\\n") ||
	    lstat("/etc/banana/update-enabled",&marker)==0 ||
	    !banana_env("BANANA_FLYCAST_OWNER_TEST","1") ||
	    !banana_env("SDL_VIDEODRIVER","offscreen") || !banana_env("SDL_BANANA_PANELS","top") ||
	    !banana_env("SDL_BANANA_TOP","DSI-1")) return false;
	const char *fd=getenv("BANANA_DRM_LEASE_FD");
	if (!fd || !*fd || *fd<'1' || *fd>'9') return false;
	unsigned long n=0;
	for (const char *p=fd;*p;p++) {
		if (*p<'0'||*p>'9'||n>(2147483647UL-(*p-'0'))/10UL) return false;
		n=n*10+(*p-'0');
	}
	if(n<3||fcntl((int)n,F_GETFD)<0)return false;
	for(const char *key:{"XDG_CONFIG_HOME","XDG_DATA_HOME"}) {
		const char *x=getenv(key);
		if(!x||strncmp(x,"/data/banana/owner-flycast-sa-test/",strlen("/data/banana/owner-flycast-sa-test/"))!=0)return false;
	}
	// Strict private SDL2 checks live DSI-1 membership independently.
	return true;
}
'''
 s=once(s,'#include "ui/duo.h"\nint main(int argc, char* argv[])\n{','#include "ui/duo.h"\n'+marker+'int main(int argc, char* argv[])\n{\n\tif (!banana_private_top(argc,argv)) { fprintf(stderr,"Owner-local EasyCast top-only test refused\\n"); return 69; }')
 s=once(s,'\tfor (const auto& dir : find_system_config_dirs())\n\t\tadd_system_config_dir(dir);\n\tfor (const auto& dir : find_system_data_dirs())\n\t\tadd_system_data_dir(dir);','\t// No global or cwd config/BIOS fallback for this test.')
 s=once(s,'\tcommon_linux_setup();','\tif(!SDL_GetCurrentVideoDriver() || strcmp(SDL_GetCurrentVideoDriver(),"offscreen")) return 69;\n\tcommon_linux_setup();')
 s=once(s,'\ttry {\n\t\tmainui_loop();','\tint banana_result=0;\n\ttry {\n\t\tmainui_loop();')
 s=once(s,'\t\tERROR_LOG(BOOT, "mainui_loop error: %s", e.what());','\t\tERROR_LOG(BOOT, "mainui_loop error: %s", e.what());\n\t\tbanana_result=74;')
 s=once(s,'\t\tERROR_LOG(BOOT, "mainui_loop unknown exception");','\t\tERROR_LOG(BOOT, "mainui_loop unknown exception");\n\t\tbanana_result=74;')
 return once(s,'\treturn duo::restartRequested() ? 75 : 0;','\treturn banana_result;')
edit('core/linux-dist/main.cpp',main)
(root/'private-transforms-second.json').write_text(json.dumps(changed,indent=2,sort_keys=True)+'\n')
print('Second guarded source transforms',len(changed),'file rows')
