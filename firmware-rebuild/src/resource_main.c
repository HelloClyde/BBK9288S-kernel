/* SPDX-License-Identifier: Apache-2.0 - original resource manager dispatch. */
#include "resource_manager_abi.h"

static void mouse_position(unsigned position)
{RM_H(0x2307044)=(unsigned short)position;RM_H(0x2307046)=(unsigned short)(position>>16);}
static unsigned selected_text(unsigned output)
{
    unsigned selected=(unsigned)native_gui_SendMessage(RM_W(0x2307790),0xf188,0,0);
    RM_H(0x2307534)=(unsigned short)selected;
    native_gui_SendMessage(RM_W(0x2307790),0xf189,(unsigned)(short)selected,output);
    return selected;
}

RM_FN(native_resource_window_proc)
int native_resource_window_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case 0x60:{
        RM_B(0x2307fa1)=0;RM_B(0x23072b8)=0;
        RM_W(0x2307fac)=0;RM_W(0x2307fb0)=0;RM_W(0x2307c54)=0;RM_W(0x2307d44)=0;
        native_resource_PaintBackground(window);RM_W(0x230704c)=0xffffffffu;
        native_runtime_strcpy(0x23072dc,0x2232198);
        RM_B(0x2307050)=0;RM_W(0x23072a8)=0;RM_W(0x23072ac)=0;
        RM_B(0x23079ec)=0;RM_B(0x2307794)=0;
        RM_W(0x2307790)=native_resource_CreateList(window);
        native_gui_SendMessage(RM_W(0x2307790),0xf184,0,0);
        native_resource_PopulateList(0x2231ff4);
        native_gui_SendMessage(RM_W(0x2307790),0xf186,0,0);RM_W(0x2307c50)=1;
        unsigned width=RM_W(0x23806d4);
        unsigned edit=native_gui_CreateWindowEx(0x2232220,0x2231f20,0x48001000,0,102,0,0,(int)width,20,window,0);
        RM_W(0x2307fa4)=edit;if(edit==0xffffffffu)return edit;
        native_gui_SendMessage(edit,0xf0c5,600,1);
        native_gui_SendMessage(RM_W(0x2307fa4),0x134,1,0x2232198);
        native_gui_SetFocus(RM_W(0x2307790));break;
    }
    case 0xb1:
        native_resource_PaintBitmap(window,0x2231730,0,180,160,20);break;
    case 1:{
        native_gui_SendMessage(window,0xb1,0,0);mouse_position(lp);
        int item=native_resource_HitToolbar(RM_H(0x2307044),RM_H(0x2307046));
        RM_W(0x230704c)=(unsigned)item;
        if(item!=-1){RM_B(0x23072b8)=1;native_resource_PaintToolbar(window,(unsigned)item);}
        break;
    }
    case 0x50:{
        mouse_position(lp);
        int item=native_resource_HitToolbar((unsigned short)lp,(unsigned short)(lp>>16));
        if(item==-1 && RM_B(0x23072b8)==1)native_gui_InvalidateRect(window,0,1);
        break;
    }
    case 2:{
        if(RM_W(0x230704c)==0xffffffffu)break;
        RM_B(0x23072b8)=0;mouse_position(lp);
        unsigned current=(unsigned)native_resource_HitToolbar(RM_H(0x2307044),RM_H(0x2307046));
        RM_W(0x2307048)=current;unsigned previous=RM_W(0x230704c);
        if(previous==current && previous<=4){
            switch(previous){
            case 0:native_resource_StageClipboard(window);native_gui_InvalidateRect(window,0,1);break;
            case 1:
                native_resource_SetStandbyEnabled(0);native_resource_PasteSelection(window);native_resource_SetStandbyEnabled(1);
                RM_B(0x2307fa1)=1;RM_W(0x2307fac)=0;RM_W(0x2307fb0)=0;
                native_gui_InvalidateRect(window,0,1);break;
            case 2:
                native_resource_SetStandbyEnabled(0);native_resource_DeleteSelection(window);native_resource_SetStandbyEnabled(1);
                RM_B(0x2307fa1)=1;RM_W(0x2307fac)=0;RM_W(0x2307fb0)=0;
                native_gui_InvalidateRect(window,0,1);break;
            case 3:
                selected_text(0x2307538);
                if(!native_runtime_strcmp(0x2307538,0x2232130))break;
                native_resource_RunPropertiesWindow();native_gui_SendMessage(RM_W(0x2307790),0xf1b3,0,0);
                native_gui_InvalidateRect(window,0,1);break;
            case 4:
                native_resource_RenameSelection(window);RM_B(0x2307fa1)=1;
                native_gui_InvalidateRect(window,0,1);native_gui_SendMessage(RM_W(0x2307790),0xf1b3,0,0);break;
            }
        }
        native_gui_SendMessage(RM_W(0x2307fa4),0x134,1,0x23072dc);
        native_gui_SetFocus(RM_W(0x2307790));native_gui_InvalidateRect(window,0,1);break;
    }
    case 0x10:
        if((unsigned short)wp==28){
            RM_W(0x23072ac)=(unsigned)native_gui_SendMessage(RM_W(0x2307790),0xf188,0,0);
            native_gui_PostMessage(window,0x120,130,0);
        }else if((unsigned short)wp==1){
            if(RM_W(0x2307c50)==1)native_gui_SendMessage(window,0x66,0,0);
            else native_resource_Navigate(window,0x2232130);
        }
        break;
    case 0x31:native_gui_SendMessage(window,2,0,0);break;
    case 0x120:
        if((unsigned short)wp==130){
            unsigned notification=wp>>16;
            if(notification==1)RM_W(0x23072ac)=(unsigned)native_gui_SendMessage(RM_W(0x2307790),0xf188,0,0);
            else if(notification==7){
                RM_W(0x23072a8)=(unsigned)native_gui_SendMessage(RM_W(0x2307790),0xf188,0,0);
                if(RM_W(0x23072a8)==RM_W(0x23072ac)){
                    unsigned selected=(unsigned)native_gui_SendMessage(RM_W(0x2307790),0xf188,0,0);RM_W(0x23072a8)=selected;
                    native_gui_SendMessage(RM_W(0x2307790),0xf189,selected,0x2307050);
                    native_resource_Navigate(window,0x2307050);
                }
                RM_W(0x23072ac)=RM_W(0x23072a8);
            }
        }
        break;
    case 0x7fd:RM_HELP(window,0x2230fac);break;
    case 0x66:
        native_gui_DestroyControl(RM_W(0x2307790));native_gui_DestroyControl(RM_W(0x2307fa4));
        native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}

static void message_loop(unsigned window,unsigned all_windows)
{
    native_message message;
    while(native_gui_GetMessage(&message,all_windows?0:window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
}
RM_FN(native_resource_RunPropertiesWindow)
void native_resource_RunPropertiesWindow(void)
{
    native_gui_main_create create;native_resource_BuildPropertiesWindow(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window!=0xffffffffu)message_loop(window,1);
}
RM_FN(native_resource_RunRenameWindow)
void native_resource_RunRenameWindow(void)
{
    native_gui_main_create create;native_resource_BuildRenameWindow(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window!=0xffffffffu)message_loop(window,0);
}
RM_FN(native_resource_manager)
int native_resource_manager(int unused_parent)
{
    (void)unused_parent;
    if(!(unsigned char)native_resource_HasPermission())return RM_MESSAGE_BOX(0,0x2232248,0x2231f34,0x100000);
    native_gui_main_create create;native_resource_BuildMainWindow(&create);
    unsigned window=native_gui_CreateMainWindow(&create);if(window==0xffffffffu)return -1;
    message_loop(window,1);int result=native_fs_chdir((const char*)0x2232198);
    if(RM_B(0x2307fa1)==1){
        native_launcher_scan_downloaded();
        /* Home ignores this PFUN return. The original carries the last void
         * callee's private R4; no return meaning is established for that
         * branch. C returns deterministic zero, separately reported. */
        return 0;
    }
    return result;
}
