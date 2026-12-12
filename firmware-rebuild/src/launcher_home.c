/* SPDX-License-Identifier: Apache-2.0 - original home window policy.
 * GUI, filesystem and integer providers are linked C. Program loading,
 * modal MessageBox, selected builtins, rendering and unrelated system
 * services remain explicit original assembly boundaries.
 */
#include "native_launcher.h"
static unsigned downloaded_path(unsigned category,unsigned item,unsigned builtin_count)
{
    return 0x22a6e08+category*24600u+(item-builtin_count)*820u;
}
static void tab_image(unsigned dc,unsigned category)
{
    unsigned x=native_runtime_signed_remainder(category,5)<<5;
    unsigned y=native_runtime_map_divide(category,5)*23u;
    native_gui_backend_BasicPutSubImage(dc,(int)x,(int)y,32,23,0x21d4d70,(int)x,(int)y);
}
static void list_activate(unsigned item)
{
    unsigned category=L_W(0x22a6dd4),parameter=0,path;
    if(category==3){
        unsigned start=L_W(0x238079c),builtins=L_W(0x23808e0);
        unsigned first=start+builtins;
        if((int)item>=(int)first && item<=first+7u){
            if(L_W(0x2380794))path=0x22ba4bc+start*820u;
            else path=downloaded_path(L_W(0x22a6dd4),item,L_W(0x23808d4+L_W(0x22a6dd4)*4u));
        }else path=downloaded_path(L_W(0x22a6dd4),item,L_W(0x23808d4+L_W(0x22a6dd4)*4u));
        L_W(0x22a6de4)=path;
        parameter=item-L_W(0x238079c);
    }else if(category==6){
        unsigned start=L_W(0x23807a0),builtins=L_W(0x23808ec);
        unsigned first=start+builtins;
        if((int)item>=(int)first && item<=first+8u){
            if(L_W(0x2380798))path=0x22cc838+start*820u;
            else path=downloaded_path(L_W(0x22a6dd4),item,L_W(0x23808d4+L_W(0x22a6dd4)*4u));
        }else path=downloaded_path(L_W(0x22a6dd4),item,L_W(0x23808d4+L_W(0x22a6dd4)*4u));
        L_W(0x22a6de4)=path;
        parameter=item-L_W(0x23807a0);
    }else{
        path=downloaded_path(category,item,L_W(0x23808d4+category*4u));
        L_W(0x22a6de4)=path;
    }
    native_launcher_enqueue(item,L_W(0x22a6de4),parameter);
}
static int hit(unsigned packed)
{
    return native_launcher_grid_hit((unsigned short)packed,(int)(packed>>16),0,0,32,23,32,23,5,2,10);
}
static void run_selected(unsigned window,unsigned parameter)
{
    L_W(0x2380790)=1;
    native_launcher_backend_trace(0x21e5954);
    L_W(0x23807a8)=0;
    do{
        L_W(0x23807ac)=0;
        if(L_B(0x22a6c30)){
            L_W(0x23807b0)=2;
            native_launcher_backend_load_program(0x22a6c38,parameter);
        }else{
            L_W(0x23807b0)=1;
            ((native_app_entry)L_W(0x22a6c34))((int)window);
        }
        native_gui_ThrowAwayMessages(0);
    }while(L_W(0x23807ac));
    L_W(0x2380790)=0;
    native_launcher_backend_trace(0x21e5960);
    if(L_W(0x2380744))native_launcher_backend_audio(0);
    native_fs_chdir((const char*)0x21e596c);
    native_launcher_visibility(1,1);
    native_launcher_backend_device_mode(1);
    L_W(0x23807b0)=0;
    if(native_launcher_backend_return_condition() && L_W(0x2380748)){
        L_W(0x2380748)=0;native_launcher_backend_return_home(window);
    }
}
LAUNCH_FN(native_home_proc)
int native_home_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case 0x60:
        native_launcher_scan_downloaded();native_launcher_empty_hook();
        L_W(0x22a42a4)=native_launcher_create_list(window);
        native_launcher_select_category(window,0,0);
        L_W(0x22a6d88)=0;L_W(0x22a6dd4)=0;
        native_launcher_backend_task_window(window);
        native_launcher_backend_input_reset();
        native_launcher_backend_attach_window(window);
        native_launcher_backend_refresh_resources();
        native_launcher_filter_builtin();
        if((unsigned char)native_launcher_backend_boot_warning()){
            native_launcher_backend_MessageBox(window,0x21e5934,0x21e5944,0x100000);
            L_W(0x2380748)=1;
            if(!L_W(0x23807a8)){
                native_gui_PostMessage(native_gui_desk_FirstVisible(),0x7fe,0,0);
                L_W(0x23807ac)=1;
            }
            native_launcher_backend_shell_activate(0);
            native_launcher_select_entry(0x90003,0);
            if(!L_W(0x23807ac))native_gui_PostMessage(window,0x7f6,L_W(0x23807ac),L_W(0x23807ac));
        }
        if(native_launcher_backend_return_condition() && !L_W(0x2380748))
            native_launcher_backend_return_home(window);
        break;
    case 0x83a:
        native_launcher_select_category(L_W(0x238066c),L_W(0x22a6dd4),L_W(0x22a6dd4));break;
    case 0x7fd:
        native_launcher_backend_window_image(window,0x21e2b4c);
        L_W(0x23807a8)=1;
        if(L_W(0x23807ac)){
            L_W(0x23807ac)=0;native_gui_PostMessage(L_W(0x238066c),0x7f6,0,0);
        }
        break;
    case 0xb1:{
        volatile DC *dc=native_gui_BeginPaint(window);
        native_gui_backend_DrawBitmap(L_ADDR(dc),0,0,160,46,0x21d4630);
        tab_image(L_ADDR(dc),L_W(0x22a6dd4));native_gui_EndPaint(window,dc);break;
    }
    case 0x120:
        if((unsigned short)wp==230 && (wp>>16)==7){
            unsigned item=(unsigned)native_gui_SendMessage(L_W(0x22a42a4),0xf19f,0,0);
            if(item==0xffffffffu)return 0;
            list_activate(item);
        }
        break;
    case 1:{
        native_gui_SetCapture(window);
        if((lp>>16)>45){L_W(0x2380804)=0xffffffffu;break;}
        int index=hit(lp);
        if(index==-1){native_launcher_draw_tabs();return 0;}
        L_W(0x2380804)=(unsigned)index;
        if((unsigned)index==L_W(0x22a6dd4))break;
        L_W(0x2380800)=1;L_W(0x22a42ac)=(unsigned)index;
        volatile DC *dc=native_gui_GetClientDC(window);
        native_gui_SetInstantPaint(1);
        native_gui_backend_DrawBitmap(L_ADDR(dc),0,0,160,46,0x21d4630);
        tab_image(L_ADDR(dc),L_W(0x22a42ac));
        native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);break;
    }
    case 2:{
        native_gui_ReleaseCapture();
        if(!L_W(0x2380800))return 0;
        L_W(0x2380800)=0;
        if((lp>>16)>45){native_launcher_draw_tabs();return 0;}
        int index=hit(lp);
        if((unsigned)index!=L_W(0x2380804)) {native_launcher_draw_tabs();return 0;}
        if(index==-1)break;
        char unused[100];native_launcher_backend_format(L_ADDR(unused),0x21e5950,(unsigned)index);
        L_W(0x22a42ac)=(unsigned)index;
        native_launcher_select_category(window,(unsigned)index,L_W(0x22a6dd4));
        L_W(0x22a6dd4)=L_W(0x22a42ac);native_launcher_draw_tabs();break;
    }
    case 16:L_W(0x23807fc)=1;return 0;
    case 49:L_W(0x23807fc)=wp>>16;break;
    case 18:{
        if(!L_W(0x23807fc))return 0;
        L_W(0x23807fc)=0;
        unsigned key=(unsigned short)wp;
        if(key==103 || key==108){
            if(L_W(0x23807b0))return 0;
            unsigned child=native_gui_GetDlgItem(window,230);
            unsigned count=(unsigned)native_gui_SendMessage(child,0xf18b,0,0);
            unsigned caret=(unsigned)native_gui_SendMessage(child,0xf19f,0,0);
            unsigned next=key==103?(caret?caret-1u:count-1u):(caret==count-1u?0:caret+1u);
            native_gui_SendMessage(child,0xf19e,next,0);return 0;
        }
        if(key==105 || key==106){
            if(L_W(0x23807b0))return 0;
            unsigned old=L_W(0x22a6dd4);
            unsigned next=key==105?(old?old-1u:9):(old==9?0:old+1u);
            L_W(0x22a6dd4)=next;
            native_launcher_select_category(window,L_W(0x22a6dd4),old);
        }else if(key==28){native_gui_SendMessage(window,0x120,0x700e6,0);return 0;}
        else if(key==1)native_gui_InvalidateRect(window,0,1);
        native_gui_InvalidateRect(window,0,1);break;
    }
    case 102:
        if(L_W(0x22a6c1c))native_gui_DestroyMainWindow(L_W(0x22a6c1c));
        if(L_W(0x22a42a4))native_gui_DestroyMainWindow(L_W(0x22a42a4));
        native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    case 0x7f6:run_selected(window,lp);break;
    default:break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
