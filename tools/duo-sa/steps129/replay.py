"""Inject only in the disposable ARM64 dashboard test tree."""
from pathlib import Path
p = Path('src/main.cpp')
s = p.read_text()
anchor = '''                if(sys=="ps2"){
                    for(int i=0;i<3;++i)if(!pad(Key::DOWN))return 2;'''
if s.count(anchor)!=1:
    raise ValueError('unknown 125 replay')
p.write_text(s.replace(anchor,'''                if(sys=="psp" || sys=="dreamcast" || sys=="saturn" || sys=="duckstation"){
                    const auto file=o.data+"/rpg-per-game.conf";
                    std::ifstream in(file);
                    const std::string before((std::istreambuf_iterator<char>(in)),{});
                    in.close();
                    const char* satKeys[]={"resolution","frameskip","compute","interlace"};
                    const char* keys[]={"resolution","frameskip","vsync",sys=="psp"?"sound":"fps"};
                    const char* satStart[]={"3","on","on","off"};
                    const char* start[]={sys=="duckstation"?"2":"1","0","on","on"};
                    const char* satRight[]={"2","off","off","on"};
                    const char* right[]={sys=="duckstation"?"3":"2","1","off","off"};
                    const bool sat=sys=="saturn";
                    if(!pad(Key::RIGHT)||!pad(Key::LEFT))return 2;
                    for(int j=0;j<3;++j)if(!pad(Key::DOWN))return 2;
                    for(int i=0;i<(sys=="duckstation"?1:4);++i){
                        const auto id=rpg::key(sys+"/Fixture.iso")+"."+(sat?satKeys[i]:keys[i]);
                        auto value=[&](){return getConfValue(file,id,"");};
                        if(!pad(Key::RIGHT)||value()!=(sat?satRight[i]:right[i])||
                           !pad(Key::LEFT)||value()!=(sat?satStart[i]:start[i])){
                            logf("FAIL horizontal %s row=%d got=%s",sys.c_str(),i,value().c_str());
                            return 2;
                        }
                        if(!pad(Key::DOWN))return 2;
                    }
                    if(!pad(Key::LEFT)||!pad(Key::RIGHT)||!settings.ownerPageOpen())return 2;
                    // Restore fixture-only options so 106 golden files remain comparable.
                    std::ofstream restore(file,std::ios::trunc);
                    restore<<before;
                    restore.close();
                    if(!restore)return 2;
                    logf("PASS horizontal SA %s",sys.c_str());
                }
'''+anchor))
