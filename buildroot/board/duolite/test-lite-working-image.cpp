#include "lite_working_image.h"
#include <cstdio>
int main(int n,char **a) {
 if(n!=5)return 2;
 int lock=-1;
 const auto path=lite_disk::open_copy(a[1],a[2],a[3],a[4],".hdm",lock);
 if(path.empty()||lock<0)return 69;
 int second=-1;
 if(!lite_disk::open_copy(a[1],a[2],a[3],a[4],".hdm",second).empty()||second!=-1)return 3;
 ::close(lock);
 std::puts(path.c_str());
 return 0;
}
