/* SPDX-License-Identifier: Apache-2.0
 * Original shared selection window. Like the stock list control, index
 * and result are signed. The same descriptor is reused until dismissal. */
#include "resource_manager_abi.h"

#define OPTIONS_LIST RM_W(0x22f803cu)
unsigned native_gui_GetWindowAdditionalData(unsigned);
unsigned native_gui_GetWindowAdditionalData2(int);
#include "native_gui_window_lifecycle_api.h"
void native_gui_Help(int,unsigned char *);

typedef struct { char title[20]; unsigned icon; } option_item;
typedef struct {
    int count;
    const volatile option_item *items;
    char title[20];
    int left,top,right,bottom;
    unsigned reserved,style;
    int selected;
} option_menu;
_Static_assert(sizeof(option_item)==24 && offsetof(option_menu,selected)==52,"options ABI");

RM_FN(native_options_CreateList)
unsigned native_options_CreateList(int window,const volatile option_menu *options)
{
    unsigned rect[4];
    native_gui_GetClientRect(window,rect);
    unsigned list=native_gui_CreateWindowEx(0x220fd28u,0x220fd28u,0x0802e201u,0,
            100,rect[0],rect[1],rect[2],rect[3],window,0);
    if (list==~0u) return list;
    for (int index=0;index<options->count;index++) {
        const volatile option_item *item=options->items+index;
        launcher_list_item row;
        /* Original add path does not use the insertion position field. */
        row.string=(unsigned)item;
        row.flags=0;
        row.icon=item->icon;
        native_gui_SendMessage(list,0xf180,0,(unsigned)&row);
    }
    return list;
}

RM_FN(native_options_WindowProc)
int native_options_WindowProc(int window,int message,unsigned wp,unsigned lp)
{
    switch (message) {
    case 0x60: {
        OPTIONS_LIST=0;
        volatile option_menu *menu=(volatile option_menu *)native_gui_GetWindowAdditionalData(window);
        OPTIONS_LIST=native_options_CreateList(window,menu);
        if (OPTIONS_LIST==~0u) {
            OPTIONS_LIST=0;
            native_gui_SendMessage(window,0x66,0,0);
        } else {
            native_gui_SendMessage(OPTIONS_LIST,0xf186,menu->selected,0);
            native_gui_SetFocus(OPTIONS_LIST);
        }
        break;
    }
    case 0xb1:
        native_gui_UpdateWindow(OPTIONS_LIST,1);
        break;
    case 0x7fd:
        native_gui_Help(window,(unsigned char *)0x220fbd4u);
        break;
    case 0x66:
        if (wp!=0xfd) RM_W(native_gui_GetWindowAdditionalData2(window))=~0u;
        if (OPTIONS_LIST) native_gui_DestroyControl(OPTIONS_LIST);
        native_gui_DestroyMainWindow(window);
        native_gui_PostQuitMessage(window);
        break;
    case 0x120:
        if ((wp&0xffffu)==100 && (wp>>16)==7) {
            int selected=native_gui_SendMessage(OPTIONS_LIST,0xf188,0,0);
            if (selected!=-1) {
                volatile option_menu *menu=(volatile option_menu *)native_gui_GetWindowAdditionalData(window);
                RM_W(native_gui_GetWindowAdditionalData2(window))=(unsigned)selected;
                menu->selected=selected;
                native_gui_PostMessage(window,0x66,0xfd,0);
            }
        }
        break;
    case 0x10:
        if (wp==1) {
            RM_W(native_gui_GetWindowAdditionalData2(window))=~0u;
            native_gui_PostMessage(window,0x66,0xfd,0);
        }
        break;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
