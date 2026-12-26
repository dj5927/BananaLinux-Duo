                if(sys=="ps2"){
                    for(int row=4;row<=6;row++){
                        if(!pad(Key::DOWN)||settings.testRow()!=row)return 10;
                        if(!pad(Key::RIGHT)||!pad(Key::RIGHT))return 11;
                        if(!pad(Key::LEFT)||!pad(Key::RIGHT)||settings.testRow()!=row)return 12;
                    }
                    if(!pad(Key::DOWN)||settings.testRow()!=7)return 13;
                    if(!pad(Key::UP)||settings.testRow()!=6)return 14;
                }
