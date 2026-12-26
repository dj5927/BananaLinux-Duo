                banana::Armsx2OwnerMenu handshake;
                using EditorEvent=banana::Armsx2OwnerMenu::Event;
                std::string request;
                auto send=[&](const std::string& x){request=x;return true;};
                if(sys=="ps2"){
                    const std::string path=o.headless+"session162";
                    auto publish=[&](std::string phase,std::string detail){
                        const auto body=phase+"\n"+detail+"\n"+caps+"\n";
                        int fd=open(path.c_str(),O_CREAT|O_WRONLY|O_TRUNC|O_NOFOLLOW,0600);
                        if(fd<0)return false;
                        bool ok=write(fd,body.data(),body.size())==(ssize_t)body.size();
                        return close(fd)==0 && ok;
                    };
                    auto start=[&](double t){
                        return banana::requestPs2Editor(handshake,settings.ownerPageOpen(),t,path,getuid());
                    };
                    auto receive=[&](double t){
                        banana::owner_sa::Status s;
                        if(!banana::owner_sa::readStatus(path,s,getuid()))return EditorEvent::RecoveryRequired;
                        auto e=handshake.consume(s.detail,t);
                        settings.ownerPs2Ready=settings.ownerPageOpen() && handshake.editorOpen();
                        return e;
                    };
                    if(!publish("starting","Loading") || start(0) || handshake.busy())return 41;
                    if(!pad(Key::A)||!settings.ownerPageOpen()||settings.testRow()!=2)return 42;
                    if(!pad(Key::B)||settings.ownerPageOpen())return 43;
                    if(!publish("running","Ready")||start(10)||!pad(Key::MENU)||!pad(Key::DOWN)||
                       settings.testRow()!=2 || !start(20))return 44;
                    handshake.tick(20,true,send);
                    if(request!="BANANA_MENU PAUSE 1\n" || !pad(Key::A) || settings.testRow()!=2)return 45;
                    if(!publish("running","BANANA_MENU PAUSE OK 99")||receive(25)!=EditorEvent::None||
                       settings.ownerPs2Ready||!pad(Key::A)||settings.testRow()!=2)return 46;
                    if(!publish("running","BANANA_MENU PAUSE OK 1")||receive(30)!=EditorEvent::OpenEditor||
                       !settings.ownerPs2Ready||settings.testRow()!=2)return 47;
                    unlink(path.c_str());
                }
