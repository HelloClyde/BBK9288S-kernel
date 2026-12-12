/* SPDX-License-Identifier: Apache-2.0 - factory physical display transfer. */
#include "native_recovered_calls.h"
#define WORD(a) (*(volatile unsigned*)(a))
void native_gui_hw_CopyBytes(const volatile unsigned char*,volatile unsigned char*,unsigned,unsigned);
/* Fixed low-memory boot/display ABI. Its original body is an explicit
 * remaining boundary, not represented here as C or an instruction array. */
void native_gui_boot_DisplayTransfer(int,int,int,int);
__attribute__((used,noinline,section(".c_native_gui_MemToScreen")))
void native_gui_MemToScreen(int x1,int y1,int x2,int y2)
{
    if(WORD(0x22932ec))return;
    if(WORD(0x23806d0))native_gui_boot_DisplayTransfer(x1,y1,x2,y2);
    else native_gui_hw_CopyBytes((const volatile unsigned char*)WORD(0x2268098),(volatile unsigned char*)WORD(0x226809c),0x2580,0x77000000);
}
