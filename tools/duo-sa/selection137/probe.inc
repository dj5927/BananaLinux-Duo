        else if(op=="selection-check"){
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
                const std::string caps="BANANA_SA_CAPS_V1:quit,save,load,fast";
                if(!pad(Key::MENU)||!settings.ownerPageOpen())return 2;
                if(!pad(Key::DOWN)||settings.testRow()!=2)return 3;
                for(int row:{1,4,5,6}){
                    if(!touch(118+34*row)||settings.testRow()!=2){
                        logf("FAIL disabled touch sys=%s row=%d focus=%d",sys.c_str(),row,settings.testRow());
                        return 4;
                    }
                }
                if(!pad(Key::DOWN)||settings.testRow()!=3||!pad(Key::UP)||settings.testRow()!=2)return 5;
                if(sys=="ps2" || sys=="duckstation"){
                    settings.gameTouch(55*k,254*k,true);
                    settings.ownerSaLaunchStatus("running","",caps);
                    if(settings.gameTouch(55*k,254*k,false)!=Settings::G_NONE || settings.testRow()!=2)return 6;
                    if(!pad(Key::UP)||settings.testRow()!=1)return 7;
                    settings.ownerSaLaunchStatus("failed","","");
                    if(settings.testRow()!=0 || !settings.ownerPageOpen())return 8;
                    settings.ownerSaLaunchStatus("running","",caps);
                    if(!pad(Key::DOWN)||settings.testRow()!=1||!pad(Key::DOWN)||settings.testRow()!=2)return 9;
                }
                if(!pad(Key::B)||settings.ownerPageOpen())return 10;
                logf("PASS selection %s",sys.c_str());
            }
        }
