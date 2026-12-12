/* SPDX-License-Identifier: Apache-2.0 - USB connection panel lifecycle. */
#include "native_launcher_flow.h"
FLOW_FN(native_launcher_gui_gate_open)
void native_launcher_gui_gate_open(void){L_B(0x2380678)=1;}
FLOW_FN(native_launcher_gui_gate_close)
void native_launcher_gui_gate_close(void){L_B(0x2380678)=0;}
FLOW_FN(native_launcher_restore_input)
int native_launcher_restore_input(void)
{
    if(L_W(0x22931e8))return -1;
    unsigned target=L_W(0x22a4218);
    if(!target)target=native_gui_GetActiveWindow();
    (void)launcher_flow_backend_ime_open((int)target);return 0;
}
FLOW_FN(native_launcher_usb_panel_gate)
void native_launcher_usb_panel_gate(unsigned show)
{
    if(!L_W(0x2380670))return;
    if(show){
        L_W(0x22a4364)=native_gui_desk_FirstVisible();
        native_launcher_gui_gate_close();
        if(L_W(0x22931e8)){L_W(0x2380870)=1;launcher_flow_backend_ime_close();}
        else L_W(0x2380870)=0;
        native_gui_ShowWindow(L_W(0x2380670),0x100);
        L_S(0x238078a)=1;L_W(0x2380778)=1;
        native_gui_InvalidateRect(L_W(0x2380668),0,0);
    }else{
        if(!native_gui_IsWindowVisible(L_W(0x2380670)))return;
        native_gui_ReleaseCapture();(void)launcher_flow_backend_unregister_hook((int)L_W(0x2380760));
        L_W(0x2380760)=0xffffffffu;native_launcher_gui_gate_open();
        native_gui_ShowWindow(L_W(0x2380670),0);L_W(0x2380778)=0;L_S(0x238078a)=0;
        native_gui_InvalidateRect(L_W(0x2380668),0,0);
        unsigned restore=L_W(0x22a4364);
        if(restore){native_gui_SetActiveWindow(restore);L_W(0x22a4364)=0;}
        if(L_W(0x2380870)==1)native_launcher_restore_input();
    }
}
FLOW_FN(native_launcher_usb_panel_create)
void native_launcher_usb_panel_create(volatile native_gui_main_create *out)
{
    out->style=0x08000000;out->exstyle=8;out->caption=0x21e5a2c;
    out->menu=0;out->icon=0;out->callback=native_launcher_usb_panel_proc;
    out->left=0;out->top=0;out->right=(int)L_W(0x23806d4);out->bottom=(int)L_W(0x23806d8);
    out->background=native_gui_GetSysPixelIndex(15);out->additional_data=0;out->host=0;
}
FLOW_FN(native_launcher_usb_panel_proc)
int native_launcher_usb_panel_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case 96:
        native_runtime_strcpy(0x22a4324,0x21e5aac);native_runtime_strcpy(0x22a4344,0x21e5abc);
        if(!native_gui_desk_IsTimerInstalled(window,L_W(0x2380868)))native_gui_SetTimer(window,L_W(0x2380868),12000);
        break;
    case 0x144:launcher_flow_backend_usb_poll();break;
    case 0x831:
        L_B(0x238086c)=1;native_runtime_strcpy(0x22a4324,0x21e5ad4);native_runtime_strcpy(0x22a4344,0x21e5ae4);
        native_gui_InvalidateRect(window,0,1);break;
    case 0x832:L_B(0x238086c)=0;native_gui_SendMessage(window,102,0,0);break;
    case 177:{
        volatile DC *dc=native_gui_BeginPaint(window);
        native_gui_backend_DrawBitmap(L_ADDR(dc),0,0,L_W(0x23806d4),L_W(0x23806d8),0x21d6ef4);
        native_gui_backend_BasicTextOutLen((int)(L_ADDR(dc)),45,102,(const signed char*)(0x22a4324),-1);
        native_gui_backend_BasicTextOutLen((int)(L_ADDR(dc)),0,220,(const signed char*)(0x22a4344),-1);
        native_gui_EndPaint(window,dc);break;
    }
    case 18:
        if((unsigned short)wp==1 && !L_B(0x238086c)){
            native_ros_sus_tsk(3);native_gui_SendMessage(window,102,0,0);
        }break;
    case 2:if(L_B(0x238086c))launcher_flow_backend_connection_action();break;
    case 102:
        native_gui_KillTimer(window,L_W(0x2380868));native_ros_sus_tsk(3);
        native_launcher_backend_attach_window(window);native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    default:break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
__attribute__((used,noinline))
void native_launcher_compat_shell_activate(unsigned show){native_launcher_usb_panel_gate(show);}
