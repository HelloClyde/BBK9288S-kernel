/* SPDX-License-Identifier: Apache-2.0 */
#ifndef SETTINGS_SLIDER_ABI_H
#define SETTINGS_SLIDER_ABI_H
#include "system_settings_abi.h"
#include "settings_slider_sdk.h"
#define SL(a) ((volatile SettingsSlider *)(unsigned)(a))
#define SP(a) ((SettingsSlider *)(unsigned)(a))
/* GNU/Clang may_alias is the explicit native-word storage view. It preserves
 * factory volatile32 access, including SDK pointer-valued data fields; the
 * externally visible struct and every callback keep their actual SDK types. */
typedef unsigned __attribute__((may_alias)) settings_alias_word;
#define SW(a,offset) (*(volatile settings_alias_word *)((unsigned)(a)+(offset)))
SettingsSlider *native_settings_CreateSlider(unsigned,const SettingsRectangle *,const unsigned char *,const SettingsRectangle *,const unsigned char *,const unsigned char *,int,unsigned);
int native_settings_SliderProc(int,int,unsigned,unsigned);
unsigned native_settings_RegisterSlider(void);
void native_settings_UnregisterSlider(void);
void native_settings_SliderPaint(unsigned,unsigned);
void native_settings_SliderKey(unsigned,unsigned);
void native_settings_SliderDown(unsigned,unsigned,unsigned);
void native_settings_SliderMove(unsigned,unsigned,unsigned);
void native_settings_SliderUp(unsigned,unsigned,unsigned);
unsigned native_gui_GetWindowAdditionalData(unsigned);
void native_gui_ReleaseCapture(void);
unsigned native_runtime_map_divide(unsigned,unsigned);
#endif
