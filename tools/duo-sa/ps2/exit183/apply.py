from pathlib import Path
p=Path('integrate.py')
s=p.read_text()
a="    (out/'Main.cpp').write_text(s)"
b="""    shutdown='VMManager::Shutdown(s_stop_request.Take(EmuConfig.SaveStateOnShutdown));'
    if s.count(shutdown)!=1:raise ValueError(shutdown)
    s=s.replace(shutdown,'''#if defined(BANANA_OWNER_ARMSX2_PRIVATE_TEST)
    if(!gameEdits.finish(gameSettingsPath,VMManager::GetSerialForGameSettings(),VMManager::GetDiscCRC()))
        Console.Error("PS2: native game settings not saved during shutdown");
#endif
    '''+shutdown)
"""
assert s.count(a)==1
p.write_text(s.replace(a,b+a))
p=Path('edits.inc')
with p.open('a') as f:f.write(r'''
    edit.begin(cfg,game,serial,crc+2);
    std::ofstream(cfg,std::ios::app)<<prefix<<"ps2_resolution = 1\n";
    CHECK(edit.finish(cfg,serial,crc+2));
    std::ofstream(cfg,std::ios::app)<<prefix<<"ps2_resolution = 1.5\n";
    CHECK(edit.finish(cfg,serial,crc+2));
    INISettingsInterface atExit(fresh);
    CHECK(atExit.Load());
    CHECK(atExit.GetStringValue("EmuCore/GS","upscale_multiplier",&val)&&val=="1");
    puts("PASS pending change consumed once on exit");
''')
p=Path('integrate.py')
s=p.read_text()
a="*flags,'-ffile-prefix-map='"
assert s.count(a)==1
p.write_text(s.replace(a,"*flags,'-ffile-prefix-map='+str(Path(__file__).resolve().parent)+'=/banana/exit183', '-ffile-prefix-map='"))
