#pragma once
#include <string_view>
namespace banana {
// Kairo98 lower-screen native settings editor. The top lease remains with
// RetroArch, which already services its exact stdin host PAUSE/RESUME
// commands while paused. No SIGSTOP, no upper menu borrow, no states.
class Kairo98OwnerMenu {
public:
    enum class Event { None, OpenEditor, PauseFailed, ResumeFailed, Closed };
private:
    enum class State { Idle, SendPause, AwaitPause, Open, SendResume, AwaitResume, Failed };
    State state_ = State::Idle;
    double deadline_=0, next_=0, replyBy_=0;
    void beginResume(double now) {
        state_=State::SendResume; deadline_=now+2000; next_=now;
    }
public:
    bool request(double now) {
        if(state_!=State::Idle)return false;
        state_=State::SendPause;deadline_=now+700;next_=now;return true;
    }
    bool busy() const { return state_!=State::Idle; }
    bool editorOpen() const { return state_==State::Open; }
    void close(double now) {
        if(state_==State::Open || state_==State::AwaitPause)beginResume(now);
        else if(state_==State::SendPause)state_=State::Idle;
    }
    void childGone() { state_=State::Idle; }
    // Send exactly one atomic short FIFO command; caller retains the common
    // replies reader and forwards only complete lines to consume().
    template<class Send> Event tick(double now,bool childAlive,bool stopping,Send send) {
        if(!childAlive){childGone();return Event::None;}
        if(stopping)close(now);
        if(state_==State::SendPause) {
            if(now>=deadline_){state_=State::Idle;return Event::PauseFailed;}
            if(now>=next_){
                next_=now+50;
                if(send("BANANA_MENU PAUSE\n")){state_=State::AwaitPause;deadline_=now+1000;}
            }
        } else if(state_==State::AwaitPause && now>=deadline_) {
            // PAUSE may have reached RA just before its ACK deadline. Always
            // cancel it with idempotent RESUME; never open an unacknowledged editor.
            beginResume(now);return Event::PauseFailed;
        } else if(state_==State::SendResume || state_==State::AwaitResume) {
            if(now>=deadline_){state_=State::Failed;return Event::ResumeFailed;}
            if(state_==State::AwaitResume && now>=replyBy_){state_=State::SendResume;next_=now;}
            if(state_==State::SendResume && now>=next_){
                next_=now+50;
                if(send("BANANA_MENU RESUME\n")){state_=State::AwaitResume;replyBy_=now+500;}
            }
        }
        return Event::None;
    }
    bool consume(std::string_view line,double now,Event& event) {
        event=Event::None;
        if(line=="BANANA_MENU PAUSE OK" || line=="BANANA_MENU PAUSE FAIL") {
            if(state_==State::AwaitPause) {
                if(line=="BANANA_MENU PAUSE OK" && now<deadline_) {
                    state_=State::Open; event=Event::OpenEditor;
                } else {
                    beginResume(now);event=Event::PauseFailed;
                }
            }
            // Delayed PAUSE while cancelling, or a duplicate reply, cannot open the editor.
            return true;
        }
        if(line=="BANANA_MENU RESUME OK" || line=="BANANA_MENU RESUME FAIL") {
            if(state_==State::AwaitResume || state_==State::SendResume) {
                if(line=="BANANA_MENU RESUME OK"){state_=State::Idle;event=Event::Closed;}
                else {state_=State::SendResume;next_=now+50;}
            }
            return true;
        }
        return false;
    }
};
}
