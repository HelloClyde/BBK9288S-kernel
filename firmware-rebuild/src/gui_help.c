/* SPDX-License-Identifier: Apache-2.0 - original SDK Help1 and its window. */
#include "native_download_dictionary.h"
#include "native_gui_messagebox.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define HW(a) (*(volatile unsigned*)(unsigned)(a))
#define HELP_CHILD HW(0x229375cu)
#define HELP_TEXT HW(0x2293760u)
int native_gui_help_Proc(int,int,unsigned,unsigned);
FN(native_gui_help_BuildMain)
void native_gui_help_BuildMain(volatile native_gui_main_create *info)
{
    info->style=0x28000000u;info->exstyle=0;info->caption=0x20cf668u;
    info->menu=0;info->icon=0;info->host=0;info->callback=native_gui_help_Proc;
    info->left=0;info->top=0;info->right=(int)(HW(0x23806d4u)-1u);
    info->bottom=(int)(HW(0x23806d8u)-21u);
    info->background=native_gui_GetSysPixelIndex(15);info->additional_data=0;
}
FN(native_gui_help_Proc)
int native_gui_help_Proc(int window,int message,unsigned wp,unsigned lp)
{
    switch((unsigned)message){
    case 0x60:{
        Rect bounds;native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
        HELP_CHILD=native_gui_CreateWindowEx(0x20cf65cu,0x20cf664u,0x08182801u,0,120,0,0,
            (int)((unsigned)bounds.right+1u),(int)((unsigned)bounds.bottom+1u),(unsigned)window,0);
        native_gui_SetFocus(HELP_CHILD);
        native_gui_SendMessage((int)HELP_CHILD,0x134,0,0x20cf664u);break;
    }
    case 0x10:
        if(wp==105u)wp=104u;
        else if(wp==106u)wp=109u;
        else if(wp==1u)native_gui_SendMessage(window,0x66,0,0);
        break;
    case 2:case 4:case 9:case 11:HW(0x23806dcu)=0;break;
    case 0x66:
        native_gui_DestroyControl(HELP_CHILD);native_gui_DestroyMainWindow((unsigned)window);
        native_gui_PostQuitMessage((unsigned)window);return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
FN(native_gui_Help)
void native_gui_Help(int parent,unsigned char *help_string)
{
    if(!help_string)return;
    native_gui_ShowWindow((unsigned)parent,0);
    unsigned filtered=native_gui_messagebox_InputFiltered();
    if(filtered)native_gui_messagebox_CloseIME();
    native_gui_main_create info;native_message message;
    native_gui_help_BuildMain(&info);unsigned window=native_gui_CreateMainWindow(&info);
    /* The factory does not restore the hidden parent on creation failure. */
    if(window==0xffffffffu)return;
    HELP_TEXT=(unsigned)help_string;
    native_gui_SendMessage((int)HELP_CHILD,0x134,0,(unsigned)help_string);
    while(native_gui_GetMessage(&message,0)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    if(parent){native_gui_ShowWindow((unsigned)parent,0x100);native_gui_InvalidateRect((unsigned)parent,0,1);}
    if(filtered)(void)native_launcher_restore_input();
}
