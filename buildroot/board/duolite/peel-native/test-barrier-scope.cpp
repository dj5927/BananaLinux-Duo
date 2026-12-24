// SPDX-License-Identifier: GPL-3.0-or-later
#include "peel_adreno_barrier.h"
#include <cassert>
#include <cstdio>
using OpenGL::PeelGsAdrenoStorageOrder;
int main() {
  assert(PeelGsAdrenoStorageOrder(true,"FD610"));
  assert(PeelGsAdrenoStorageOrder(true,"FD610 (Mesa)"));
  assert(PeelGsAdrenoStorageOrder(true,"Adreno (TM) 610"));
  assert(!PeelGsAdrenoStorageOrder(false,"FD610"));
  const char* denied[]={"FD6100","FD730","Adreno (TM) 740","llvmpipe","Panfrost","",nullptr};
  for (const char* renderer: denied)
    assert(!PeelGsAdrenoStorageOrder(true,renderer));
  std::puts("PASS only explicit profile and exact Adreno 610 renderer enable storage ordering");
}
