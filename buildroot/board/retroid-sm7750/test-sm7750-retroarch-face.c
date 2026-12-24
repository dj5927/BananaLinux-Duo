/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "input/banana_sm7750_faces.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
   unsigned id;
   int mask;
   const unsigned ids[] = {RETRO_DEVICE_ID_JOYPAD_A, RETRO_DEVICE_ID_JOYPAD_B,
      RETRO_DEVICE_ID_JOYPAD_X, RETRO_DEVICE_ID_JOYPAD_Y};
   static const int nintendo[] = {1,0,2,3}, xbox[] = {0,1,3,2};
   static const int faces[] = {0,1,2,3}, lite[] = {1,0,2,3};
   static const int analog[] = {2,5}, digital[] = {6,7};
   const char *duo = "retroid-duo", *plus = "retroid-duo-lite-plus";
   const char *name = "Retroid Pocket Duo Gamepad", *phys = "rsinput-gamepad/input0";
   const uint16_t face_mask = (1u << ids[0]) | (1u << ids[1]) | (1u << ids[2]) | (1u << ids[3]);
   assert(banana_sm7750_native_face_abi(duo,name,phys,3,0x2022,0x3001,0,faces,analog,0));
   assert(banana_sm7750_native_face_abi(plus,name,phys,3,0x2022,0x3001,0,faces,digital,1));
   assert(!banana_sm7750_native_face_abi(plus,name,phys,3,0x2022,0x3001,0,faces,analog,0));
   assert(!banana_sm7750_native_face_abi(duo,name,phys,3,0x2022,0x3001,0,faces,digital,1));
   assert(!banana_sm7750_native_face_abi(duo,name,phys,3,0x2022,0x3001,0,lite,analog,0));
   assert(!banana_sm7750_native_face_abi(duo,name,"USB",3,0x2022,0x3001,0,faces,analog,0));
   assert(!banana_sm7750_native_face_abi(duo,name,phys,3,0x2022,0x3001,1,faces,analog,0));
   assert(!banana_sm7750_native_face_abi(duo,name,phys,3,0x2f24,1,0,faces,analog,0));
   assert(!banana_sm7750_native_face_abi("duolite",name,phys,3,0x2022,0x3001,0,faces,analog,0));
   for (id=0;id<=16;++id)
   {
      unsigned i;
      int n=-1,x=-1;
      for (i=0;i<4;++i) if (id==ids[i]) { n=nintendo[i]; x=xbox[i]; }
      assert(banana_sm7750_sdl_face(id,banana_sm7750_face_policy("nintendo"))==n);
      assert(banana_sm7750_sdl_face(id,banana_sm7750_face_policy("xbox"))==x);
      assert(banana_sm7750_sdl_face(id,banana_sm7750_face_policy("individual"))==-1);
      assert(banana_sm7750_sdl_face(id,banana_sm7750_face_policy(NULL))==-1);
   }
   for (mask=0;mask<65536;++mask)
   {
      unsigned other;
      for (other=0;other<16;++other)
      {
         uint16_t other_mask=0;
         for(id=0;id<4;++id) if (other & (1u<<id)) other_mask |= 1u<<ids[id];
         assert(banana_sm7750_remap_sources((uint16_t)mask, other_mask)==
              (((uint16_t)mask & ~face_mask) | other_mask));
      }
   }
   puts("PASS RetroArch exact Duo/Plus SDL ABI, 65,536x16 native-only source combinations and all face policies");
   return 0;
}
