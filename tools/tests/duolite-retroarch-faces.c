/* SPDX-License-Identifier: GPL-3.0-or-later */
/* This compiles against the helper extracted/applied from the real RA patch. */
#include <assert.h>
#include <stdio.h>
#include "banana_duolite_faces.h"

static const unsigned keys[] = {RETRO_DEVICE_ID_JOYPAD_A, RETRO_DEVICE_ID_JOYPAD_B,
                               RETRO_DEVICE_ID_JOYPAD_X, RETRO_DEVICE_ID_JOYPAD_Y};

#ifdef BANANA_TEST_REAL_SDL2
#include <SDL.h>
static int check_sdl(void)
{
   SDL_VirtualJoystickDesc desc = {0};
   SDL_Joystick *joy;
   SDL_GameController *game;
   char guid[64], mapping[256];
   unsigned raw, face;
   const int abi[4] = {1,0,2,3};
   desc.version = SDL_VIRTUAL_JOYSTICK_DESC_VERSION;
   desc.type = SDL_JOYSTICK_TYPE_GAMECONTROLLER;
   desc.nbuttons = 4;
   desc.vendor_id = 0x2f24;
   desc.product_id = 1;
   desc.name = "Retroid Pocket Duo Lite Gamepad";
   assert(SDL_Init(SDL_INIT_GAMECONTROLLER) == 0);
   int index = SDL_JoystickAttachVirtualEx(&desc);
   assert(index >= 0);
   SDL_JoystickGetGUIDString(SDL_JoystickGetDeviceGUID(index),guid,sizeof guid);
   snprintf(mapping,sizeof mapping,"%s,Retroid Pocket Duo Lite Gamepad,a:b1,b:b0,x:b2,y:b3,platform:Linux,",guid);
   assert(SDL_GameControllerAddMapping(mapping) >= 0);
   game = SDL_GameControllerOpen(index);
   assert(game);
   joy = SDL_GameControllerGetJoystick(game);
   int actual[4];
   for (face = 0; face < 4; ++face)
   {
      SDL_GameControllerButtonBind b = SDL_GameControllerGetBindForButton(game,(SDL_GameControllerButton)face);
      actual[face] = b.bindType == SDL_CONTROLLER_BINDTYPE_BUTTON ? b.value.button : -1;
   }
   assert(banana_duo_native_face_abi(SDL_JoystickName(joy),
               SDL_JoystickGetVendor(joy),SDL_JoystickGetProduct(joy),actual));
   for (raw = 0; raw < 16; ++raw)
   {
      for (face = 0; face < 4; ++face)
         assert(SDL_JoystickSetVirtualButton(joy,(int)face,(raw>>face)&1) == 0);
      SDL_GameControllerUpdate();
      for (face = 0; face < 4; ++face)
      {
         int n = banana_duo_sdl_face(keys[face], BANANA_DUO_NINTENDO);
         int x = banana_duo_sdl_face(keys[face], BANANA_DUO_XBOX);
         assert(SDL_GameControllerGetButton(game,(SDL_GameControllerButton)n) == ((raw>>abi[face])&1));
         assert(SDL_GameControllerGetButton(game,(SDL_GameControllerButton)x) == ((raw>>abi[face^1])&1));
      }
   }
   SDL_GameControllerClose(game);
   assert(SDL_JoystickDetachVirtual(index) == 0);
   SDL_Quit();
   return 0;
}
#endif

int main(void)
{
   unsigned source, other, face;
   const int standard[4]={1,0,2,3}, raw[4]={0,1,2,3}, unbound[4]={1,0,-1,3};
   assert(banana_duo_native_face_abi("Retroid Pocket Duo Lite Gamepad",0x2f24,1,standard));
   assert(!banana_duo_native_face_abi("Retroid Pocket Duo Lite Gamepad",0x2f24,1,raw));
   assert(!banana_duo_native_face_abi("Retroid Pocket Duo Lite Gamepad",0x2f24,1,unbound));
   assert(!banana_duo_native_face_abi("Retroid Pocket Duo Lite Gamepad",0x2f24,2,standard));
   assert(!banana_duo_native_face_abi("Retroid Pocket Duo Gamepad",0x2022,0x3001,standard));
   assert(!banana_duo_native_face_abi("Xbox Controller",0x045e,0x028e,standard));
   assert(banana_duo_face_policy("individual") == BANANA_DUO_INDIVIDUAL);
   assert(banana_duo_face_policy(NULL) == BANANA_DUO_INDIVIDUAL);
   for (face=0; face<4; face++)
   {
      assert(banana_duo_sdl_face(keys[face], banana_duo_face_policy("nintendo")) == (int)face);
      assert(banana_duo_sdl_face(keys[face], banana_duo_face_policy("xbox")) == (int)(face^1));
      assert(banana_duo_sdl_face(keys[face], BANANA_DUO_INDIVIDUAL) == -1);
   }
   assert(banana_duo_sdl_face(RETRO_DEVICE_ID_JOYPAD_R2, BANANA_DUO_XBOX) == -1);
   for (source=0; source<65536; source++)
      for (other=0; other<16; other++)
      {
         const uint16_t mask=0x0303;
         uint16_t mapped=(other&3)|((other&12)<<6);
         assert(banana_duo_remap_sources(source,mapped|0xfcfc) == ((source&~mask)|mapped));
      }
#ifdef BANANA_TEST_REAL_SDL2
   check_sdl();
   puts("PASS 16 real SDL2 virtual-controller face masks for Nintendo and Xbox");
#endif
   puts("PASS native ABI, policy, all non-face sources and non-native face input masks");
   return 0;
}
