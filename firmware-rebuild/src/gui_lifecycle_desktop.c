/* SPDX-License-Identifier: Apache-2.0 */
#include "gui_lifecycle_internal.h"
LIFE_FN(native_gui_lifecycle_InitDesktopConfiguration)
unsigned native_gui_lifecycle_InitDesktopConfiguration(void){return 1;}
LIFE_FN(native_gui_lifecycle_InitDesktopState)
unsigned native_gui_lifecycle_InitDesktopState(void)
{
    if(!native_gui_lifecycle_InitDesktopConfiguration())return 0;
    LIFE_WORD(0x22931e0)=0;LIFE_WORD(0x22931dc)=0;
    LIFE_WORD(0x22931ec)=0;LIFE_WORD(0x22931e8)=0;LIFE_WORD(0x2293248)=0;
    return 1;
}
LIFE_FN(native_gui_lifecycle_InitDesktopCursors)
void native_gui_lifecycle_InitDesktopCursors(void)
{
    /* Addresses are original bitmap data records, not executable code. */
    LIFE_WORD(0x2293250)=0x209ae94;LIFE_WORD(0x2293254)=0x209ae4c;
    LIFE_WORD(0x2293258)=0x209ae4c;LIFE_WORD(0x229325c)=0x209aedc;
    LIFE_WORD(0x2293260)=0x209a6e8;LIFE_WORD(0x2293264)=0x209a71c;
    LIFE_WORD(0x2293268)=0x209a750;LIFE_WORD(0x229326c)=0x209a784;
    LIFE_WORD(0x2293270)=0x209a7b8;LIFE_WORD(0x2293274)=0x209a7ec;
    LIFE_WORD(0x2293278)=0x209a820;LIFE_WORD(0x229327c)=0x209a854;
    LIFE_WORD(0x2293280)=0x209af6c;LIFE_WORD(0x2293284)=0x209afac;
    LIFE_WORD(0x2293288)=0x209afec;LIFE_WORD(0x229328c)=0x209afec;
    LIFE_WORD(0x2293290)=0x209ab58;LIFE_WORD(0x2293294)=0x209ab98;
    LIFE_WORD(0x2293298)=0x209abd8;LIFE_WORD(0x229329c)=0x209abd8;
    LIFE_WORD(0x22932a0)=0x209accc;LIFE_WORD(0x22932a4)=0x209ad0c;
    LIFE_WORD(0x22932a8)=0x209ad4c;LIFE_WORD(0x22932ac)=0x209ad4c;
    LIFE_WORD(0x22932b0)=0x209a888;LIFE_WORD(0x22932b4)=0x209ac58;
}
LIFE_FN(native_gui_lifecycle_InitDesktopMetrics)
void native_gui_lifecycle_InitDesktopMetrics(void)
{
    LIFE_WORD(0x22932c8)=0x23805f4;LIFE_WORD(0x22932cc)=0x2380604;
    LIFE_WORD(0x22932d0)=0x2380614;LIFE_WORD(0x22932d4)=0x2380624;
    LIFE_WORD(0x22932d8)=0x2380634;LIFE_WORD(0x22932dc)=0x2380644;
    LIFE_WORD(0x22932e0)=0x2380654;
}
LIFE_FN(native_gui_lifecycle_InitDesktop)
unsigned native_gui_lifecycle_InitDesktop(void)
{
    LIFE_WORD(0x22932e4)=0;LIFE_WORD(0x22932ec)=0;
    LIFE_WORD(0x2293238)=0;LIFE_WORD(0x229323c)=0;
    native_gui_desk_InitZList((volatile ZList*)0x2293210,0);
    native_gui_desk_InitZList((volatile ZList*)0x229321c,0);
    native_gui_InitBlockDataHeap((volatile BlockHeap*)0x2293200,20,16);
    native_gui_InitBlockDataHeap((volatile BlockHeap*)0x22931f0,20,32);
    if(!native_gui_lifecycle_InitDesktopState())return 0;
    native_gui_lifecycle_InitDesktopCursors();native_gui_lifecycle_InitDesktopMetrics();
    native_gui_desk_InitFilters();LIFE_WORD(0x22931e4)=0;LIFE_WORD(0x22932e8)=0;
    return 1;
}
