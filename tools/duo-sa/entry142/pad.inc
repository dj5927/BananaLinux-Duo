                auto pad=[&](Key key){
                    bool stick=getenv("TEST_STICK")!=nullptr;
                    bool button=getenv("TEST_BUTTON")!=nullptr;
                    input_event ev[2]{};
                    const bool horizontal=key==Key::LEFT || key==Key::RIGHT;
                    const bool axis=!button && (horizontal || key==Key::UP || key==Key::DOWN);
                    ev[0].type=axis?EV_ABS:EV_KEY;
                    ev[0].code=horizontal?(axis?(stick?ABS_X:ABS_HAT0X):(key==Key::LEFT?BTN_DPAD_LEFT:BTN_DPAD_RIGHT)):
                        key==Key::R?BTN_TR:key==Key::L?BTN_TL:key==Key::START?BTN_START:
                        key==Key::MENU?(getenv("TEST_F1")?KEY_F1:BTN_MODE):key==Key::UP?(button?BTN_DPAD_UP:stick?ABS_Y:ABS_HAT0Y):key==Key::DOWN?(button?BTN_DPAD_DOWN:stick?ABS_Y:ABS_HAT0Y):key==Key::A?BTN_EAST:BTN_SOUTH;
                    ev[1]=ev[0];ev[0].value=axis?(stick?100:1)*(key==Key::LEFT || key==Key::UP?-1:1):1;
                    if(write(pipeFd[1],ev,sizeof ev)!=sizeof ev)return false;
                    int edges=0;bool handled=false,bad=false;
                    replay.read(pipeFd[0],[&](const InputEvent& event){
                        bad|=event.key!=key || event.type!=(edges?InputEvent::RELEASE:InputEvent::PRESS);
                        handled|=settings.rpgKeyEvent(event,action);
                        bad|=action!=Settings::G_NONE;
                        ++edges;
                    });
                    return edges==2 && handled && !bad;
                };
