        else if(op=="shared-options-check"){
            const float k=o.h/480.0f;
            for(const std::string sys:{"ps2","psp","dreamcast","saturn","duckstation","gameandwatch"}){
                settings.gameClose();
                settings.gameSystem(sys);
                settings.gameRom("/data/roms/Fixture.iso");
                settings.gameProjectKey(sys+"/Fixture.iso");
                settings.gameOwnerExitOnly(true);
                settings.ownerPs2Ready=true;
                settings.gameOpen("QA",sys,1,true);
                settings.gameUpdate(1000);
                settings.gameUpdate(3000);
                settings.gameRender();
                auto pad=[&](Key key){
                    InputEvent e{};
                    e.key=key;
                    e.code=key==Key::MENU?BTN_MODE:0;
                    for(auto edge:{InputEvent::PRESS,InputEvent::RELEASE}){
                        e.type=edge;
                        Settings::GameAction a=Settings::G_NONE;
                        settings.rpgKeyEvent(e,a);
                        if(a!=Settings::G_NONE)return false;
                    }
                    return true;
                };
                auto touch=[&](float y){
                    settings.gameTouch(55*k,y*k,true);
                    return settings.gameTouch(55*k,y*k,false)==Settings::G_NONE;
                };
                if(!pad(Key::MENU)||!settings.ownerPageOpen()||!touch(182))return 2;
                settings.gameRender();
                if(!save(1,o.headless+sys+"-options.png"))return 2;
                int count=sys=="duckstation"?1:sys=="gameandwatch"?0:4;
                const char *ps2[]={"ps2_resolution","ee_cycle_rate","ee_cycle_skip","turbo_speed"};
                const char *sat[]={"resolution","frameskip","compute","interlace"};
                const char *base[]={"resolution","frameskip","vsync",sys=="psp"?"sound":"fps"};
                const auto file=o.data+"/rpg-per-game.conf";
                auto value=[&](int i){
                    const auto field=sys=="ps2"?ps2[i]:sys=="saturn"?sat[i]:base[i];
                    return getConfValue(file,rpg::key(sys+"/Fixture.iso")+"."+field,"");
                };
                for(int i=0;i<count;++i){
                    if(!pad(Key::A)||value(i).empty())return 2;
                    const auto first=value(i);
                    if(!pad(Key::RIGHT)||value(i)==first||!pad(Key::LEFT)||value(i)!=first)return 2;
                    if(!pad(Key::DOWN))return 2;
                }
                if(!pad(Key::RIGHT)||!pad(Key::LEFT))return 2;
                for(int i=0;i<count;++i){
                    const auto first=value(i);
                    if(!touch(118+34*i)||value(i)==first||!pad(Key::LEFT)||value(i)!=first)return 2;
                }
                if(count && !pad(Key::DOWN))return 2;
                if(!pad(Key::DOWN)||!pad(Key::UP)||!pad(Key::A)||!settings.ownerPageOpen())return 2;
                if(!pad(Key::B)||settings.ownerPageOpen())return 2;
                if(!getConfValue(o.data+"/sa-quick.conf",sys+".perf","").empty())return 2;
                logf("PASS shared options %s count=%d",sys.c_str(),count);
            }
        }
