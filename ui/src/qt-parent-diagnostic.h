// SPDX-License-Identifier: MIT
#pragma once
#include <functional>
#include <string>
namespace banana {class Display;class Input;}
namespace banana::qt_parent {
bool available();
struct Result {
    bool started=false,firstFrame=false,inputObserved=false,cleanStop=false;
    bool displaySafe=true,supervised=true,voluntary=false,inputSamplePending=false;
    std::string logPath;
};
// Existing UI retains KMS and input. No raw device fd is passed to children.
// Caller owns exact fresh menu restoration after this returns.
Result run(Display&,Input&,int signalFd,const std::function<void(const std::string&)>&);
}
