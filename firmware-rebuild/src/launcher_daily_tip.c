/* SPDX-License-Identifier: Apache-2.0 - factory daily-tip modal window. */
#include "native_launcher_flow.h"
static int tip_hit(unsigned packed)
{
    return native_launcher_spaced_grid_hit((unsigned short)packed,(int)(packed>>16),16,72,54,90,56,90,3,1,2);
}
static void next_tip(void)
{
    L_B(0x22a4320)=(unsigned char)(L_B(0x22a4320)+1u);
    if(L_B(0x22a4320)>17)L_B(0x22a4320)=1;
}
static void tip_button(unsigned window,unsigned index,unsigned image)
{
    launcher_point16 point;
    native_launcher_cell_origin(&point,index,16,72,54,90,56,90,3);
    volatile DC *dc=native_gui_GetClientDC(window);native_gui_SetInstantPaint(1);
    /* Halfword loads in the original zero-extend the stored coordinates. */
    unsigned x=(unsigned short)point.x,y=(unsigned short)point.y;
    native_gui_backend_BasicPutSubImage(L_ADDR(dc),(int)x,(int)y,39,19,image,(int)x,(int)y);
    native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
}
FLOW_FN(native_launcher_daily_tip_proc)
int native_launcher_daily_tip_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case 96:native_launcher_backlight_notify(1);L_B(0x22a4320)=native_settings_GetLanguage();break;
    case 16:L_W(0x2380858)=1;break;
    case 18:{
        if(!L_W(0x2380858))return 0;
        L_W(0x2380858)=0;unsigned key=(unsigned short)wp;
        if(key==103||key==105){
            L_B(0x22a4320)=(unsigned char)(L_B(0x22a4320)-1u);
            if(!L_B(0x22a4320))L_B(0x22a4320)=17;
            native_gui_InvalidateRect(window,0,0);
        }else if(key==108||key==106){next_tip();native_gui_InvalidateRect(window,0,0);}
        else if(key==28){
            L_W(0x2380768)=!L_W(0x2380768);native_launcher_backlight_notify(L_W(0x2380768));
        }else if(key==1)native_gui_SendMessage(window,102,0,0);
        break;
    }
    case 49:native_gui_SendMessage(window,102,0,0);break;
    case 1:{
        int index=tip_hit(lp);if(index==-1)return 0;
        L_W(0x2380864)=(unsigned)index;L_W(0x238085c)=1;
        tip_button(window,(unsigned)index,0x21dafc4);native_gui_SetCapture(window);break;
    }
    case 2:{
        int x=(unsigned short)lp,y=(int)(lp>>16);
        native_gui_ScreenToClient(window,&x,&y);native_gui_ReleaseCapture();
        if(!L_W(0x238085c))return 0;
        L_W(0x238085c)=0;
        int index=native_launcher_spaced_grid_hit(x,y,16,72,54,90,56,90,3,1,2);
        if((unsigned)index!=L_W(0x2380864)){
            tip_button(window,L_B(0x2380864),0x21dbeac);return 0;
        }
        if(index==-1)return 0;
        L_W(0x2380864)=0xffffffffu;
        if(index==0){L_W(0x2380860)=!L_W(0x2380860);native_gui_InvalidateRect(window,0,0);}
        else if(index==1){next_tip();native_gui_InvalidateRect(window,0,0);}
        else if(index==2)native_gui_SendMessage(window,102,0,0);
        break;
    }
    case 177:{
        volatile DC *dc=native_gui_BeginPaint(window);
        native_gui_backend_DrawBitmap(L_ADDR(dc),0,0,150,100,0x21dbeac);
        unsigned image=L_W(0x23807b4+((unsigned)L_B(0x22a4320)-1u)*4u);
        native_gui_backend_DrawBitmap(L_ADDR(dc),28,28,117,42,image);
        if(L_W(0x2380860))native_gui_backend_DrawBitmap(L_ADDR(dc),16,72,39,19,0x21dcd94);
        native_gui_EndPaint(window,dc);break;
    }
    case 102:{
        unsigned char value=0;
        if(!L_W(0x2380860)){next_tip();value=L_B(0x22a4320);}
        native_settings_SetLanguage(value,1);
        native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    }
    default:break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
FLOW_FN(native_launcher_daily_tip_create)
void native_launcher_daily_tip_create(volatile native_gui_main_create *out,unsigned host)
{
    out->style=0x08000000;out->exstyle=8;out->caption=0x21e5aa0;out->menu=0;out->icon=0;
    out->callback=native_launcher_daily_tip_proc;
    int left=(int)(L_W(0x23806d4)-150u)/2;out->left=left;
    /* Original height load follows the left-field store: out may alias
     * the screen-size globals, so do not hoist this load above that store. */
    int top=(int)(L_W(0x23806d8)-100u)/2;out->top=top;
    out->right=(int)((unsigned)left+150u);out->bottom=(int)((unsigned)top+99u);
    out->background=native_gui_GetSysPixelIndex(16);out->additional_data=0;out->host=host;
}
FLOW_FN(native_launcher_show_daily_tip)
int native_launcher_show_daily_tip(unsigned host)
{
    native_gui_main_create create;native_message message;
    native_launcher_daily_tip_create(&create,host);
    unsigned window=native_gui_CreateMainWindow(&create);if(window==0xffffffffu)return -1;
    while(native_gui_GetMessage(&message,window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_ThrowAwayMessages(window);native_gui_MainWindowCleanup(window);
    native_gui_SetActiveWindow(native_gui_desk_FirstVisible());
    native_launcher_select_category(host,0,0);return 0;
}
__attribute__((used,noinline))
void native_launcher_compat_return_home(unsigned host){(void)native_launcher_show_daily_tip(host);}
