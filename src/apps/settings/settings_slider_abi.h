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
/* The SDK contains signed positions and pointer fields. Preserve the
 * unsigned C33 arithmetic and volatile 32-bit access at each call site.
 * Field names always refer to SettingsSlider, including both SDK rectangles. */
#define SW(a,member) (*(volatile settings_alias_word *)((unsigned)(a)+offsetof(SettingsSlider,member)))
#define ASSERT_SLIDER_WORD(member,offset) \
    _Static_assert(offsetof(SettingsSlider,member)==(offset) && \
                   sizeof(((SettingsSlider *)0)->member)==sizeof(settings_alias_word), \
                   "SDK slider field " #member)
ASSERT_SLIDER_WORD(m_hwnd,0);
ASSERT_SLIDER_WORD(m_dwStyle,4);
ASSERT_SLIDER_WORD(m_nThumbState,8);
ASSERT_SLIDER_WORD(m_pBgPic,12);
ASSERT_SLIDER_WORD(m_pThumbPicNormal,16);
ASSERT_SLIDER_WORD(m_pThumbPicDown,20);
ASSERT_SLIDER_WORD(m_nID,24);
ASSERT_SLIDER_WORD(m_nPos,28);
ASSERT_SLIDER_WORD(m_nLineSize,32);
ASSERT_SLIDER_WORD(m_nPageSize,36);
ASSERT_SLIDER_WORD(m_nRangeMax,40);
ASSERT_SLIDER_WORD(m_nRangeMin,44);
ASSERT_SLIDER_WORD(m_nRangeDelta,48);
ASSERT_SLIDER_WORD(m_nChannelWidth,52);
ASSERT_SLIDER_WORD(m_nSelStart,56);
ASSERT_SLIDER_WORD(m_nSelEnd,60);
ASSERT_SLIDER_WORD(m_dwNumTics,64);
ASSERT_SLIDER_WORD(m_pTicArray,68);
ASSERT_SLIDER_WORD(m_rtChannel.left,72);
ASSERT_SLIDER_WORD(m_rtChannel.top,76);
ASSERT_SLIDER_WORD(m_rtChannel.right,80);
ASSERT_SLIDER_WORD(m_rtChannel.bottom,84);
ASSERT_SLIDER_WORD(m_rtThumb.left,88);
ASSERT_SLIDER_WORD(m_rtThumb.top,92);
ASSERT_SLIDER_WORD(m_rtThumb.right,96);
ASSERT_SLIDER_WORD(m_rtThumb.bottom,100);
ASSERT_SLIDER_WORD(m_bEnable,104);
#undef ASSERT_SLIDER_WORD
SettingsSlider *native_settings_CreateSlider(unsigned,const SettingsRectangle *,const unsigned char *,const SettingsRectangle *,const unsigned char *,const unsigned char *,int,unsigned);
int native_settings_SliderProc(int,int,unsigned,unsigned);
unsigned native_settings_RegisterSlider(void);
void native_settings_UnregisterSlider(void);
void native_settings_SliderPaint(unsigned,unsigned);
void native_settings_SliderKey(unsigned,unsigned);
void native_settings_SliderDown(unsigned,unsigned,unsigned);
void native_settings_SliderMove(unsigned,unsigned,unsigned);
void native_settings_SliderUp(unsigned,unsigned,unsigned);
#include "native_gui_window_calls.h"
#include "native_gui_hook_calls.h"
#include "native_runtime_integer.h"
#endif
