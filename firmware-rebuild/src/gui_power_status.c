/* SPDX-License-Identifier: Apache-2.0
 * Complete originals020434FC..0204357E and02067324..0206732C.
 * No power/CPU transition is performed here. */
#include "native_gui_power_status.h"
#define STATUS_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define STATUS_WORD(a) (*(volatile unsigned *)(a))
STATUS_FN(native_gui_power_SelectStatusGraphic)
void native_gui_power_SelectStatusGraphic(unsigned raw_kind)
{
    unsigned kind=(unsigned char)raw_kind;
    switch(kind){
    case 0:
        STATUS_WORD(0x238077cu)=1;
        STATUS_WORD(0x2380774u)=0x21d54b0u;
        break;
    case 1:
        STATUS_WORD(0x238077cu)=1;
        STATUS_WORD(0x2380774u)=0x21d54f4u;
        break;
    case 2:
        STATUS_WORD(0x238077cu)=0;
        STATUS_WORD(0x2380774u)=0x21d54f4u;
        break;
    case 3:
        STATUS_WORD(0x238077cu)=0;
        STATUS_WORD(0x2380774u)=0x21d5538u;
        break;
    case 4:
        STATUS_WORD(0x238077cu)=0;
        STATUS_WORD(0x2380774u)=0x21d557cu;
        break;
    }
    unsigned window=STATUS_WORD(0x2380668u);
    if(window)(void)native_gui_PostMessage((int)window,0x838,0,0);
}
STATUS_FN(native_gui_power_AlarmPending)
unsigned native_gui_power_AlarmPending(void)
{
    return STATUS_WORD(0x22f8becu);
}
