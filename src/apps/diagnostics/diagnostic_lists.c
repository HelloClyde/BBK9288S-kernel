/* SPDX-License-Identifier: Apache-2.0
 * Original list control exercise. The two GetDC calls intentionally have
 * no matching ReleaseDC in these routines. */
#include "native_diagnostic_rom.h"
#include "native_launcher.h"
#include "native_recovered_calls.h"
#include "runtime_format_abi.h"
extern volatile int native_gui_screen_height;

LAUNCH_FN(native_diagnostic_SplitItems)
int native_diagnostic_SplitItems(int window,const volatile signed char *text)
{
    /* The stock caller contract assumes segments fit in 99 bytes. */
    char token[100];
    unsigned index=0,length=0;
    signed char current;
    while((current=text[index])!='$' && current){
        if(text[index]=='#'){
            token[length]=0;
            (void)native_gui_SendMessage(window,0xf180,0,(unsigned)token);
            length=0;
        }else token[length++]=(char)text[index];
        ++index;
    }
    token[length]=0;
    return native_gui_SendMessage(window,0xf180,0,(unsigned)token);
}

LAUNCH_FN(native_diagnostic_PopulateList)
int native_diagnostic_PopulateList(unsigned list)
{
    (void)native_gui_GetDC(list);
    launcher_list_item item;
    unsigned client[4];
    char number[12];
    item.flags=1;
    for(int i=0;i<=4;i++){
        (void)native_runtime_sprintf(number,(const char *)BBK_DIAG_TEXT(number),i);
        item.string=(unsigned)number;
        item.icon=BBK_DIAG_ICON(list_icon);
        (void)native_gui_SendMessage(list,0xf180,0,(unsigned)&item);
    }
    (void)native_gui_SendMessage(list,0xf19e,0,0);
    (void)native_gui_SetFocus(list);
    (void)native_gui_GetClientRect(list,client);
    return native_gui_SendMessage(list,0xf1b4,BBK_DIAG_PANEL(list_background),0);
}

LAUNCH_FN(native_diagnostic_CreateList)
unsigned native_diagnostic_CreateList(unsigned window)
{
    unsigned list=native_gui_CreateWindowEx(BBK_DIAG_TEXT(listbox),BBK_DIAG_TEXT(listbox3),0x808e201u,0,66,
        0,46,160,(int)((unsigned)native_gui_screen_height-66u),window,0);
    (void)native_diagnostic_PopulateList(list);
    return list;
}

LAUNCH_FN(native_diagnostic_AddLabels)
int native_diagnostic_AddLabels(unsigned list)
{
    (void)native_gui_GetDC(list);
    (void)native_gui_SendMessage(list,0xf180,0,BBK_DIAG_TEXT(short_label));
    (void)native_gui_SendMessage(list,0xf180,0,BBK_DIAG_TEXT(long_label));
    return native_gui_SendMessage(list,0xf180,0,BBK_DIAG_TEXT(short_label));
}

