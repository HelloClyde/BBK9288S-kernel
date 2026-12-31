/* SPDX-License-Identifier: Apache-2.0
 * Factory locale, stock-image and input-state dependencies. These are data
 * addresses in the original fixed RAM ABI, not retained executable bodies. */
#include "native_gui_control_messages.h"
#include "native_window_fields.h"
#include "native_shell_windows.h"
#include "native_ime_state_ram.h"
#include "native_gui_stock_images.h"
#include "native_gui_messagebox.h"
#include "native_gui_metric_palette.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"

#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_gui_locale.h"

FN(native_gui_messagebox_Translate)
const unsigned char *native_gui_messagebox_Translate(const unsigned char *text)
{
    NativeGuiLabelTable const original=native_gui_locale_original;
    NativeGuiLabelTable const translated=native_gui_locale_active;
    if(translated==original || !translated)return text;
    for(unsigned index=0;index<NATIVE_GUI_LABEL_SLOTS && original[index];++index){
        if(native_runtime_strcmp((unsigned)text,(unsigned)original[index])==0){
            /* The factory reloads the selected table after strcmp. Preserve
             * that load and a possible null translated entry. */
            return native_gui_locale_active[index];
        }
    }
    return text;
}

FN(native_gui_messagebox_GetSmallSystemIcon)
int native_gui_messagebox_GetSmallSystemIcon(int index)
{
    if((unsigned)index>=GUI_STOCK_ICON_COUNT)return 0;
    return (int)native_gui_stock_icons[index];
}

FN(native_gui_messagebox_InputFiltered)
unsigned native_gui_messagebox_InputFiltered(void)
{
    return BBK_PINNED_WINDOW!=0;
}

FN(native_gui_messagebox_CloseIME)
void native_gui_messagebox_CloseIME(void)
{
    unsigned window=*(volatile unsigned*)IME_BOOT_ADDR(window);
    if(window)(void)native_gui_SendMessage((int)window,BBK_MSG_CLOSE,0,0);
}

FN(native_gui_messagebox_UnregisterHook)
int native_gui_messagebox_UnregisterHook(int handle)
{
    return native_gui_SendMessage(0,DESK_MSG_UNREGISTERHOOK,(unsigned)handle,0);
}

FN(native_gui_GetWindowAdditionalData2)
unsigned native_gui_GetWindowAdditionalData2(int window)
{
    if(!window || *(volatile short*)GUI_WINDOW_ADDR(window,tag)!=DESKTOP_WINDOW_TAG)return 0;
    return *(volatile unsigned*)GUI_WINDOW_ADDR(window,control_state);
}

FN(native_gui_SetWindowAdditionalData2)
unsigned native_gui_SetWindowAdditionalData2(int window,unsigned value)
{
    if(!window || *(volatile short*)GUI_WINDOW_ADDR(window,tag)!=DESKTOP_WINDOW_TAG)return 0;
    volatile unsigned *field=(volatile unsigned*)GUI_WINDOW_ADDR(window,control_state);
    unsigned previous=*field;*field=value;return previous;
}

int native_gui_GetSysCharHeight(void);
FN(native_gui_messagebox_GetMainWinMetrics)
int native_gui_messagebox_GetMainWinMetrics(int index)
{
    if((unsigned)index>GUI_WINDOW_METRIC_COUNT)return 0;
    if((unsigned)(index-5)<=2)return (int)((unsigned)native_gui_GetSysCharHeight()+4);
    return (int)native_gui_window_metric_palette[index];
}
