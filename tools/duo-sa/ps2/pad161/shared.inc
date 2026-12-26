                if(!pad(Key::A)||settings.testRow()!=0)return 5;
                if(sys=="ps2"){
                    if(!pad(Key::RIGHT)||!pad(Key::DOWN)||settings.testRow()!=1||
                       !pad(Key::UP)||settings.testRow()!=0)return 6;
                }
                if(!pad(Key::B)||settings.testRow()!=2||!touch(118+34*2)||settings.testRow()!=0)return 7;
                if(sys=="ps2"){
                    if(!pad(Key::RIGHT))return 8;
                    for(int row=1;row<=3;row++){
                        if(!pad(Key::DOWN)||settings.testRow()!=row)return 10;
                        if(!pad(Key::RIGHT)||!pad(Key::RIGHT))return 11;
                        if(!pad(Key::LEFT)||!pad(Key::RIGHT)||settings.testRow()!=row)return 12;
                    }
                    if(!pad(Key::DOWN)||settings.testRow()!=4)return 13;
                    if(!pad(Key::UP)||settings.testRow()!=3)return 14;
                }
                if(!pad(Key::B)||!pad(Key::B)||settings.ownerPageOpen())return 9;
                logf("PASS entry %s",sys.c_str());
            }
        }
