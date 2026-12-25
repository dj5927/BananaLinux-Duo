#include "Preference.h"
#include <cstdio>
int main(){
    Preference p("fixture.iso");
    printf("%d %d %d\n",p.getInt("Resolution",0),int(p.getBool("frame skip",false)),int(p.getBool("Use compute shader",false)));
}
