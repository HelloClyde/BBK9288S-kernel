/* SPDX-License-Identifier: Apache-2.0 - factory physical display transfer. */
#include "native_screen_layout.h"
#include "native_recovered_calls.h"
#define WORD(a) (*(volatile unsigned*)(a))
void native_gui_hw_CopyBytes(const volatile unsigned char*,volatile unsigned char*,unsigned,unsigned);
/* Restored zero-argument boot display provider. Its raw CPU frame preserves
 * the original caller GPR/PSR ABI; the full rotation policy is ordinary C. */
#include "native_input_iram.h"
__attribute__((used,noinline,section(".c_native_gui_MemToScreen")))
void native_gui_MemToScreen(int x1,int y1,int x2,int y2)
{
    if(WORD(BBK_LCD_SHADOW_ENABLED_ADDR))return;
    if(WORD(BBK_LCD_MODE_ADDR))native_input_RotatePortraitScreen();
    else native_gui_hw_CopyBytes((const volatile unsigned char*)WORD(BBK_LCD_FRONT_ADDR),(volatile unsigned char*)WORD(BBK_LCD_SHADOW_ADDR),BBK_LCD_PAGE_BYTES,0x77000000);
}
