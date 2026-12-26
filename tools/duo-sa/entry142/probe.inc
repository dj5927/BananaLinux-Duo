                if(!pad(Key::A))return 4;
                const int first=sys=="ps2"?3:0;
                if(settings.testRow()!=first){
                    logf("FAIL performance focus %s row=%d",sys.c_str(),settings.testRow());
                    return 5;
                }
                if(sys=="ps2"){
                    if(!pad(Key::RIGHT)||!pad(Key::UP)||settings.testRow()!=2||
                       !pad(Key::DOWN)||settings.testRow()!=3)return 6;
                }
                if(!pad(Key::B)||settings.testRow()!=2||!touch(118+34*2)||settings.testRow()!=first)return 7;
                if(sys=="ps2" && !pad(Key::RIGHT))return 8;
                if(!pad(Key::B)||!pad(Key::B)||settings.ownerPageOpen())return 9;
                logf("PASS entry %s",sys.c_str());
            }
        }
