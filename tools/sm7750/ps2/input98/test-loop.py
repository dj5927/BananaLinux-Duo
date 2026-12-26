"""Execute the patched CPU pause/resume branches with a simulated VM and SDL queue."""
from pathlib import Path
import sys
import tempfile
import subprocess as sp

s=Path(sys.argv[1]).read_text()
i=s.index('    if(req.op==Op::Pause) {')
j=s.index('    if((state!=VMState::Running',i)
source = r"""
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <string>
using u64=uint64_t;
enum class InputSourceType {SDL,Keyboard};
enum class InputSubclass {ControllerAxis,ControllerButton};
struct InputBindingKey {
    u64 bits=1;
    InputSourceType source_type=InputSourceType::SDL;
    InputSubclass source_subtype=InputSubclass::ControllerButton;
};
struct InputInterceptHook {enum class CallbackResult {ContinueProcessingEvent,StopProcessingEvent};};
namespace InputManager {
    bool hook=true;
    bool HasHook(){return hook;}
    void InvokeEvents(InputBindingKey, float);
    void PollSources();
}
#include "menu-pad.h"
static OwnerMenuPad menuPad;
bool ownerPaused=false,ownerPadInstalled=true;
enum class VMState {Running,Paused};
namespace VMManager {
    VMState state=VMState::Running;
    bool fail=false;
    VMState GetState(){return state;}
    void SetPaused(bool p){if(!fail)state=p?VMState::Paused:VMState::Running;}
}
int delivered=0,polls=0;
float game=0;
void InputManager::InvokeEvents(InputBindingKey key,float value){
    if(menuPad.filter(key,value)==InputInterceptHook::CallbackResult::ContinueProcessingEvent){
        game=value; ++delivered;
    }
}
void InputManager::PollSources(){
    assert(VMManager::GetState()==VMState::Paused);
    ++polls;
    InvokeEvents({},1);
}
enum class Op {Pause, Resume};
struct Request {Op op;};
std::string result;
void control(Request req){
    result.clear();
    auto answer=[](const char* value){result=value;};
    auto state=VMManager::GetState();
""" + s[i:j] + r"""
}
int main(){
    using InputManager::InvokeEvents;
    InputManager::hook=false;
    control({Op::Pause});assert(result=="blocked");
    InputManager::hook=true;
    for(int n=1;n<=100;n++){
        InvokeEvents({},1);assert(game==1);
        control({Op::Pause});assert(result=="pause_ok" && game==0);
        int before=delivered;
        control({Op::Pause});assert(result=="pause_ok");
        InvokeEvents({},0);
        VMManager::fail=true;
        control({Op::Resume});assert(result=="blocked" && ownerPaused);
        VMManager::fail=false;
        control({Op::Resume});assert(result=="resume_ok" && !ownerPaused);
        assert(polls==2*n && before==delivered && game==0);
        InvokeEvents({},0);assert(delivered==before);
    }
    std::puts("PASS 100 pause, duplicate, queued input, refused resume, recovery cycles");
}
"""
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/'test-loop'
    sp.run(['g++','-std=c++17','-I'+str(Path(__file__).resolve().parent),'-x','c++','-','-o',exe],
           text=True,input=source,check=True)
    sp.run([exe],check=True)
