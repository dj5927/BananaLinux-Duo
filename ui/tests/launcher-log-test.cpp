#include "../src/launcher-log.h"
#include <cassert>
#include <sstream>
#include <iostream>

int main()
{
    for (const std::string text : {"", "hello", "one\ntwo\n", "\n", "한글\nerror"}) {
        std::istringstream log(text);
        assert(banana::launcherPreview(log) ==
               (text.empty() || text.back() == '\n' ? text : text + "\n"));
    }
    for (const auto length : {16383u, 16384u, 16385u, 4u*1024*1024}) {
        std::string input(length, 'x');
        input[120] = '\n';
        input += "\ntrailing content";
        std::istringstream log(input);
        assert(banana::launcherPreview(log) == input.substr(0,16384));
        assert(log.tellg() == 16384);
    }
    std::istringstream failed("unavailable");
    failed.setstate(std::ios::failbit);
    assert(banana::launcherPreview(failed).empty());
    std::cout << "PASS bounded launcher preview and stream position\n";
}
