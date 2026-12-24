#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Remove unverified arcade default EEPROM data and scope candidate to Dreamcast."""
import hashlib
from pathlib import Path
import re
import sys

def exact(text, old, new):
    if text.count(old)!=1: raise ValueError(f"unexpected pinned context {old[:100]!r}")
    return text.replace(old,new,1)

def main(root):
    naomi=root/"core/hw/naomi"
    dumped=naomi/"naomi_roms_eeprom.h"
    data=dumped.read_bytes()
    if hashlib.sha256(data).hexdigest()!="fbdacb1b53fea61cf7b853d6f008f2d0c84fd68af14d688073765f7dadb7144a":
        raise ValueError("wrong EEPROM dump source pin")
    names=re.findall(rb"static u8 (\w+_eeprom_dump)\[\]",data)
    if len(names)!=16 or len(set(names))!=16: raise ValueError("unexpected EEPROM set")
    roms=naomi/"naomi_roms.h"; s=roms.read_text()
    s=exact(s,'#include "naomi_roms_eeprom.h"','// No embedded arcade default EEPROM dumps in Dreamcast-only candidate.')
    for name in names:
        s,n=re.subn(r"\b"+name.decode()+r"\b","nullptr",s)
        if not n: raise ValueError("missing expected EEPROM reference")
    roms.write_text(s); dumped.unlink()

    retro=root/"core/libretro"
    for filename in ("libretro_core_options.h","libretro_core_options_intl.h"):
        p=retro/filename; s=p.read_text()
        s,n=re.subn(r'^\s*\{ "(?:naomi|atomiswave)",[^\n]+\},\n','',s,flags=re.M)
        if n<2 or n%2: raise ValueError("unexpected core option menu")
        p.write_text(s)
    p=retro/"libretro.cpp"; s=p.read_text()
    s=exact(s,'// Loading/unloading games\nbool retro_load_game',
'''// Scope this candidate to Dreamcast disc and homebrew formats.
static bool banana_dreamcast_path(const char *path, bool playlist)
{
   if (!path || !*path) return false;
   const char *ext = strrchr(path, '.');
   if (!ext) return false;
   std::string e(ext);
   for (char &c : e) if (c >= 'A' && c <= 'Z') c += 'a' - 'A';
   return e == ".chd" || e == ".cdi" || e == ".elf" || e == ".cue" ||
          e == ".gdi" || (playlist && e == ".m3u");
}

// Loading/unloading games
bool retro_load_game''')
    s=exact(s,'   if (!game || !game->path) return false;\n   extract_basename',
'''   if (!game || !game->path) return false;
   if (*game->path && !banana_dreamcast_path(game->path, true)) return false;
   struct retro_variable platform = { CORE_OPTION_NAME "_system", nullptr };
   if (environ_cb(RETRO_ENVIRONMENT_GET_VARIABLE, &platform) && platform.value &&
       strcmp(platform.value, "auto") && strcmp(platform.value, "dreamcast"))
      return false;
   // Do not let a failed previous load leave an arcade/old disc list.
   disk_paths.clear(); disk_labels.clear(); disk_index = 0;
   extract_basename''')
    first=s.index('      var.key = CORE_OPTION_NAME "_system";')
    last=s.index('      var.key = CORE_OPTION_NAME "_hle_bios";',first)
    s=s[:first]+'      settings.System = DC_PLATFORM_DREAMCAST;\n\n'+s[last:]
    first=s.index("   char *ext = strrchr(g_base_name, '.');",s.index("bool retro_load_game"))
    last=s.index("   if (game->path[0] == '\\0')",first)
    s=s[:first]+'''   const char *ext = strrchr(g_base_name, '.');
   if (ext && (!strcmp(ext, ".m3u") || !strcmp(ext, ".M3U") ||
       (banana_dreamcast_path(game->path,true) && !banana_dreamcast_path(game->path,false))))
   {
      if (!read_m3u(game->path)) {
         disk_paths.clear(); disk_labels.clear(); disk_index=0;
         return false;
      }
   }

'''+s[last:]
    s=exact(s,'info->valid_extensions = "chd|cdi|elf|cue|gdi|lst|bin|dat|zip|7z|m3u";',
                 'info->valid_extensions = "chd|cdi|elf|cue|gdi|m3u";')
    s=exact(s,'   else\n   {\n      char disk_label[PATH_MAX];\n      disk_label[0] = \'\\0\';\n\n      disk_paths[index] = info->path;',
'''   else
   {
      if (!banana_dreamcast_path(info->path, false)) return false;
      char disk_label[PATH_MAX];
      disk_label[0] = '\\0';

      disk_paths[index] = info->path;''')
    s=exact(s,"   if (!path || (*path == '\\0'))\n      return false;\n\n   disk_initial_index",
               "   if (!banana_dreamcast_path(path, false))\n      return false;\n\n   disk_initial_index")
    s=exact(s,'      if (line[strlen(line) - 1] == \'"\')',
               '      if (line[0] && line[strlen(line) - 1] == \'"\')')
    s=exact(s,"      if (line[0] != '\\0')\n      {\n         char disk_label[PATH_MAX];",
              """      if (line[0] != '\\0')
      {
         if (!banana_dreamcast_path(line, false)) { fclose(f); return false; }
         char disk_label[PATH_MAX];""")
    s=exact(s,'         if (path_is_absolute(line))\n         \tsnprintf(name, sizeof(name), "%s", line);\n         else\n         \tsnprintf(name, sizeof(name), "%s%s", g_roms_dir, line);',
'''         int written = path_is_absolute(line) ?
             snprintf(name, sizeof(name), "%s", line) :
             snprintf(name, sizeof(name), "%s%s", g_roms_dir, line);
         if (written < 0 || static_cast<size_t>(written) >= sizeof(name)) { fclose(f); return false; }''')
    # Reject overlong line fragments rather than accidentally treating a
    # truncated path as a valid disk or allowing a second fragment.
    s=exact(s,'   while (fgets(line, sizeof(line), f) && disk_index <= disk_paths.size())\n   {',
'''   while (fgets(line, sizeof(line), f) && disk_index <= disk_paths.size())
   {
      if (!strchr(line, '\\n') && !feof(f)) { fclose(f); return false; }''')
    p.write_text(s)
    print("Removed 16 arcade default arrays; restricted core options, initial load, M3U entries and disk swaps to Dreamcast")
if __name__=="__main__":
    main(Path(sys.argv[1]))
