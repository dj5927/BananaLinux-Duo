// SPDX-License-Identifier: MIT
#pragma once
namespace banana {
// Only the press that dismissed an acknowledged editor can hold resume.
// Give the engine one idle poll after release. Never wait indefinitely for
// a lost release (controller disconnect, dropped evdev packet).
class Ps2Release {
    int key_=0;
    double until_=0;
public:
    void dismiss(int key,double now){key_=key;until_=now+350;}
    void release(int key,double now){
        if(key_ && key_==key){
            key_=0;
            // Preserve a full idle interval even on a late release.
            until_=now+20;
        }
    }
    bool pending()const{return until_!=0;}
    bool waiting(double now){
        if(until_ && now<until_)return true;
        reset();return false;
    }
    void reset(){key_=0;until_=0;}
};
}
