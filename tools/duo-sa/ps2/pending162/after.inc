                if(sys=="ps2"){
                    if(!handshake.close(100))return 48;
                    handshake.tick(101,true,send);
                    if(request!="BANANA_MENU RESUME 2\n"||
                       handshake.consume("BANANA_MENU PAUSE OK 1",102)!=EditorEvent::None||
                       handshake.consume("BANANA_MENU RESUME OK 2",103)!=EditorEvent::Closed||
                       handshake.busy())return 49;
                    logf("PASS pending162 canceled, stale, acknowledged, resumed");
                }
