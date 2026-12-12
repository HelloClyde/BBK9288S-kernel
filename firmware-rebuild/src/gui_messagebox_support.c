/* SPDX-License-Identifier: Apache-2.0
 * Factory locale, stock-image and input-state dependencies. These are data
 * addresses in the original fixed RAM ABI, not retained executable bodies. */
#include "native_gui_messagebox.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"

#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
typedef const unsigned char *Label;
typedef Label volatile *LabelTable;

FN(native_gui_messagebox_Translate)
const unsigned char *native_gui_messagebox_Translate(const unsigned char *text)
{
    LabelTable const original=(LabelTable)0x02380504;
    LabelTable const translated=*(LabelTable volatile*)0x022930ec;
    if(translated==original || !translated)return text;
    for(unsigned index=0;original[index];++index){
        if(native_runtime_strcmp((unsigned)text,(unsigned)original[index])==0){
            /* The factory reloads the selected table after strcmp. Preserve
             * that load and a possible null translated entry. */
            return (*(LabelTable volatile*)0x022930ec)[index];
        }
    }
    return text;
}

FN(native_gui_messagebox_GetSmallSystemIcon)
int native_gui_messagebox_GetSmallSystemIcon(int index)
{
    if((unsigned)index>6)return 0;
    return ((volatile int*)0x022932c8)[index];
}

FN(native_gui_messagebox_InputFiltered)
unsigned native_gui_messagebox_InputFiltered(void)
{
    return *(volatile unsigned*)0x022931e8!=0;
}

FN(native_gui_messagebox_CloseIME)
void native_gui_messagebox_CloseIME(void)
{
    unsigned window=*(volatile unsigned*)0x0238073c;
    if(window)(void)native_gui_SendMessage((int)window,0x66,0,0);
}

FN(native_gui_messagebox_UnregisterHook)
int native_gui_messagebox_UnregisterHook(int callback)
{
    return native_gui_SendMessage(0,0x16f,(unsigned)callback,0);
}

FN(native_gui_GetWindowAdditionalData2)
unsigned native_gui_GetWindowAdditionalData2(int window)
{
    if(!window || *(volatile short*)(unsigned)window!=1)return 0;
    return *(volatile unsigned*)((unsigned)window+112);
}

FN(native_gui_SetWindowAdditionalData2)
unsigned native_gui_SetWindowAdditionalData2(int window,unsigned value)
{
    if(!window || *(volatile short*)(unsigned)window!=1)return 0;
    volatile unsigned *field=(volatile unsigned*)((unsigned)window+112);
    unsigned previous=*field;*field=value;return previous;
}

int native_gui_GetSysCharHeight(void);
FN(native_gui_messagebox_GetMainWinMetrics)
int native_gui_messagebox_GetMainWinMetrics(int index)
{
    if((unsigned)index>31)return 0;
    if((unsigned)(index-5)<=2)return (int)((unsigned)native_gui_GetSysCharHeight()+4);
    return ((volatile int*)0x02380288)[index];
}
