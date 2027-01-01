/* SPDX-License-Identifier: Apache-2.0
 * Small "Delete" item in the downloaded dictionary menu. The popup sets
 * the selection flag. It performs no filesystem mutation. */
#include "native_download_state.h"
void native_gui_SetRect(volatile native_gui_rectangle*,int,int,int,int);
#define PARENT (*(volatile unsigned*)BBK_EDT_PARENT)
#define CURRENT_FONT (*(TextLogFont*volatile*)BBK_EDT_MENU_FONT)
#define CHOSEN (*(volatile unsigned char*)BBK_EDT_DISPLAY(remove_chosen))

LAUNCH_FN(native_download_dictionary_DeleteProc)
int native_download_dictionary_DeleteProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0x60:
        native_gui_EnableWindow(PARENT,0);
        break;
    case 0xb1:{
        volatile DC *dc=native_gui_BeginPaint((unsigned)window);
        CURRENT_FONT=native_gui_SetHdcFont((int)dc,0);
        native_gui_TextOutLen((int)dc,3,2,(const signed char*)BBK_DICT_TEXT_ROM(remove_action),-1);
        native_gui_EndPaint((unsigned)window,dc);
        break;
    }
    case 1:{
        native_gui_rectangle box;
        native_gui_SetRect(&box,0,0,42,20);
        if(native_gui_PtInRect(&box,(short)lp,(short)(lp>>16))){
            native_gui_EnableWindow(PARENT,1);
            CHOSEN=1;
            native_gui_PostMessage(window,0x66,0,0);
        }
        break;
    }
    case 16:
        if(wp==1){
            native_gui_EnableWindow(PARENT,1);
            native_gui_PostMessage(window,0x66,0,0);
        }
        break;
    case 0x66:
        native_gui_DestroyLogFont(CURRENT_FONT);
        CURRENT_FONT=0;
        native_gui_DestroyMainWindow((unsigned)window);
        native_gui_SendMessage((int)PARENT,0xb1,0,0);
        native_gui_PostQuitMessage((unsigned)window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

LAUNCH_FN(native_download_dictionary_BuildDeleteMenu)
void native_download_dictionary_BuildDeleteMenu(volatile native_gui_main_create *info)
{
    info->style=0x08100000u;
    info->exstyle=0;
    info->caption=BBK_DICT_TEXT_ROM(settings_action);
    info->menu=0;
    info->icon=0;
    info->callback=native_download_dictionary_DeleteProc;
    info->left=15;
    info->top=199;
    info->right=57;
    info->bottom=219;
    info->background=native_gui_GetSysPixelIndex(15);
    info->additional_data=0;
    info->host=0;
}

LAUNCH_FN(native_download_dictionary_RunDeleteMenu)
int native_download_dictionary_RunDeleteMenu(void)
{
    native_message message;
    native_gui_main_create info;
    native_download_dictionary_BuildDeleteMenu(&info);
    unsigned window=native_gui_CreateMainWindow(&info);
    if(window==~0u)return -1;
    while(native_gui_GetMessage(&message,0)){
        native_gui_TranslateMessage(&message);
        native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    return CHOSEN;
}
