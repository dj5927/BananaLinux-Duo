                if(sys=="psp"){
                    const std::string available="BANANA_SA_CAPS_V1:quit,save,load,menu,fast";
                    settings.ownerSaLaunchStatus("starting","PPSSPP",available);
                    if(settings.ownerSaActionAllowed(Settings::G_SAVE))return 70;
                    settings.ownerSaLaunchStatus("running","Fast forward off",available);
                    for(int slot=1;slot<=5;slot++){
                        for(int row:{4,5,6}){
                            if(!pad(Key::MENU)||!settings.ownerPageOpen()||!pad(Key::DOWN)||settings.testRow()!=1)return 71;
                            for(int step=0;step<5 && settings.saQuickSlot()!=slot;step++)
                                if(!pad(Key::RIGHT))return 72;
                            if(settings.saQuickSlot()!=slot)return 73;
                            for(int i=2;i<=row;i++)
                                if(!pad(Key::DOWN)||settings.testRow()!=i)return 74;
                            expected167=row==4?Settings::G_SAVE:row==5?Settings::G_LOAD:Settings::G_FFWD;
                            if(!pad(Key::A)||settings.ownerPageOpen()||settings.saQuickSlot()!=slot)return 75;
                            expected167=Settings::G_NONE;
                        }
                    }
                    settings.ownerSaLaunchStatus("running","PPSSPP","BANANA_SA_CAPS_V1:quit");
                    if(settings.ownerSaActionAllowed(Settings::G_LOAD)||settings.ownerSaActionAllowed(Settings::G_FFWD))return 76;
                    logf("PASS PSP167 slots 1-5 and FF");
                }
