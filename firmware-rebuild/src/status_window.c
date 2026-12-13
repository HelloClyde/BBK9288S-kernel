/* SPDX-License-Identifier: Apache-2.0
 * Complete status procedure02040AAA..02041B90 including all ten local labels
 * reached through guarded ROM21E5998. Ordinary C, static draft, not installed.
 */
#include "native_status_window.h"

STATUS_FN(native_launcher_shell_visible)
unsigned native_launcher_shell_visible(void)
{return STATUS_W(0x238074cu);}

static void status_sub(volatile DC *dc,int x,int y,int width,int height,unsigned image,int source_x,int source_y)
{native_gui_PutSubImageArea((int)dc,x,y,width,height,(unsigned char *)image,source_x,source_y);}
static void status_image(volatile DC *dc,int x,int y,int width,int height,unsigned image)
{native_gui_PutImageArea((int)dc,x,y,width,height,(unsigned char *)image);}
static volatile DC *status_instant_dc(unsigned window)
{
    volatile DC *dc=native_gui_GetClientDC(window);
    native_gui_SetInstantPaint(1);
    return dc;
}
static void status_end_instant(volatile DC *dc)
{native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);}
static void status_restore_focus_and_screen(void)
{
    unsigned previous=STATUS_W(0x2380808u);
    if(previous)native_gui_SetFocus(previous);
    native_gui_MemToScreen(0,0,0,0);
}

/* Caller already owns an instant DC. Reread the original shared field after
 * arbitrary GUI calls; do not cache it for the whole operation. */
static void status_restore_pressed(volatile DC *dc)
{
    unsigned pressed=STATUS_W(0x2380820u);
    if(pressed==0 && STATUS_S(0x238078au)==0){
        status_sub(dc,0,0,29,20,0x21d55c0u,0,0);
        STATUS_W(0x2380820u)=~0u;
    }else if(pressed==1){
        status_sub(dc,30,0,19,20,0x21d55c0u,30,0);
        STATUS_W(0x2380820u)=~0u;
    }else{
        pressed=STATUS_W(0x2380820u);
        if(pressed==2){
            status_sub(dc,50,0,20,20,0x21d55c0u,50,0);
            STATUS_W(0x2380820u)=~0u;
        }else if(pressed==3){
            status_image(dc,71,2,20,20,STATUS_W(0x22a6d8cu));
            STATUS_W(0x2380820u)=~0u;
        }
    }
}

static void status_draw_power(unsigned window)
{
    volatile DC *dc=status_instant_dc(window);
    status_sub(dc,92,0,30,20,0x21d58f0u,92,0);
    STATUS_W(0x2380828u)=1;
    status_image(dc,97,6,19,10,STATUS_W(0x2380774u));
    status_end_instant(dc);
}

static void status_draw_clock_words(unsigned window)
{
    volatile DC *dc=status_instant_dc(window);
    TextLogFont *font=native_gui_SetHdcFont((int)dc,0);
    native_gui_TextOutLen((int)dc,94,4,(const signed char *)0x22a6ddcu,-1);
    native_gui_TextOutLen((int)dc,105,4,(const signed char *)0x21e597cu,-1);
    native_gui_TextOutLen((int)dc,111,4,(const signed char *)0x22a6de0u,-1);
    native_gui_DestroyLogFont(font);
    status_end_instant(dc);
}

static void status_clock_message(unsigned window)
{
    native_rtc_GetCurrDateTime((time_settings_rtc_time *)0x22a42b4u,(time_settings_rtc_date *)0x22a42c4u);
    if((STATUS_B(0x3fddu)>>7)==1u){
        unsigned previous=STATUS_H(0x22a42bcu);
        unsigned current=STATUS_H(0x22a42b4u);
        if(previous!=current || STATUS_W(0x2380828u)!=0){
            STATUS_W(0x2380828u)=0;
            unsigned format=STATUS_B(0x22a42b4u)<=9u?0x21e5978u:0x21e5950u;
            unsigned hour=STATUS_B(0x22a42b4u);
            /* Original formats the hour BEFORE reading the minute's format.
             * Keep these calls/volatile reads in their original order. */
            native_runtime_sprintf((char *)0x22a6ddcu,(const char *)format,hour);
            format=STATUS_B(0x22a42b5u)<=9u?0x21e5978u:0x21e5950u;
            unsigned minute=STATUS_B(0x22a42b5u);
            native_runtime_sprintf((char *)0x22a6de0u,(const char *)format,minute);
            status_draw_clock_words(window);
            goto remember_time;
        }
    }
    if((STATUS_B(0x3fddu)>>7)==0u){
        STATUS_W(0x2380828u)=1;
        if(STATUS_B(0x22a42b6u)&1u){
            unsigned hour=STATUS_B(0x22a42b4u);
            if(!hour)hour=12;
            else if(hour>12u)hour=(unsigned char)(STATUS_B(0x22a42b4u)-12u);
            else hour=STATUS_B(0x22a42b4u);
            unsigned format=hour<=9u?0x21e5978u:0x21e5950u;
            native_runtime_sprintf((char *)0x22a6ddcu,(const char *)format,hour);
            format=STATUS_B(0x22a42b5u)<=9u?0x21e5978u:0x21e5950u;
            unsigned minute=STATUS_B(0x22a42b5u);
            native_runtime_sprintf((char *)0x22a6de0u,(const char *)format,minute);
            status_draw_clock_words(window);
        }else{
            volatile DC *dc=status_instant_dc(window);
            TextLogFont *font=native_gui_SetHdcFont((int)dc,0);
            native_gui_TextOutLen((int)dc,94,4,(const signed char *)0x21e5980u,-1);
            unsigned text=STATUS_B(0x22a42b4u)>11u?0x21e5988u:0x21e5990u;
            native_gui_TextOutLen((int)dc,97,4,(const signed char *)text,-1);
            native_gui_DestroyLogFont(font);status_end_instant(dc);
        }
    }
remember_time:
    STATUS_B(0x22a42bcu)=STATUS_B(0x22a42b4u);
    STATUS_B(0x22a42bdu)=STATUS_B(0x22a42b5u);
}

static void status_paint(unsigned window)
{
    volatile DC *dc=native_gui_BeginPaint(window);
    unsigned mode=STATUS_W(0x2380780u);
    if(!mode){
        status_sub(dc,0,0,(int)STATUS_W(0x23806d4u),20,0x21d55c0u,0,0);
        STATUS_W(0x2380828u)=1;
        status_sub(dc,71,2,20,18,STATUS_W(0x22a6d8cu),0,0);
        native_gui_PostMessage((int)window,0x834,mode,mode);
        native_gui_PostMessage((int)window,0x838,mode,mode);
        native_gui_PostMessage((int)window,0x839,mode,mode);
    }else{
        status_sub(dc,0,0,160,20,0x21d60bcu,0,0);
        status_sub(dc,105,2,20,18,STATUS_W(0x22a6d8cu),0,0);
        status_sub(dc,124,0,35,20,0x21d55c0u,124,0);
        unsigned image=STATUS_W(0x2380768u)?0x21d58f0u:0x21d55c0u;
        status_sub(dc,124,0,35,20,image,124,0);
    }
    native_gui_EndPaint(window,dc);
}

static void status_pointer_down(unsigned window,unsigned lp)
{
    STATUS_W(0x2380818u)=1;
    native_gui_SetCapture(window);
    unsigned x=(unsigned short)lp;
    unsigned mode=STATUS_W(0x2380780u);
    if(!mode){
        volatile DC *dc=status_instant_dc(window);
        if(x<=28u){
            STATUS_W(0x2380820u)=mode;
            status_sub(dc,0,0,29,20,0x21d6e44u,0,0);
        }else if(x-30u<=18u){
            status_sub(dc,30,0,19,20,0x21d58f0u,30,0);STATUS_W(0x2380820u)=1;
        }else if(x-50u<=19u){
            status_sub(dc,50,0,20,20,0x21d58f0u,50,0);STATUS_W(0x2380820u)=2;
        }else if(x-71u<=19u){
            status_sub(dc,71,0,20,20,0x21d58f0u,71,0);STATUS_W(0x2380820u)=3;
        }else if(x-92u<=30u)STATUS_W(0x2380820u)=4;
        else if(x-124u<=35u)STATUS_W(0x2380820u)=5;
        else STATUS_W(0x2380820u)=~0u;
        status_end_instant(dc);
    }else if(x-105u<=19u){
        volatile DC *dc=status_instant_dc(window);
        status_image(dc,105,2,-19,20,0x21d6050u);
        status_end_instant(dc);STATUS_W(0x2380824u)=1;
    }else if(x-124u<=35u)STATUS_W(0x2380824u)=2;
    else STATUS_W(0x2380824u)=~0u;
}

/* Return1 only for the original immediate zero-return branches; return0
 * means the main procedure must still call DefaultMainWinProc. */
static int status_pointer_up(unsigned window,unsigned wp,unsigned lp)
{
    STATUS_W(0x2380808u)=native_gui_desk_FirstVisible();
    native_gui_ReleaseCapture();
    (void)native_gui_GetWindowCaption(STATUS_W(0x2380808u));
    if(!STATUS_W(0x2380818u)){native_launcher_usb_panel_gate(0);return 1;}
    STATUS_W(0x2380818u)=0;
    unsigned x=(unsigned short)lp,y=lp>>16;
    if(!STATUS_W(0x2380780u)){
        if(x<=28u && STATUS_W(0x2380820u)==0){
            unsigned pending=STATUS_W(0x2380764u);
            if(pending)STATUS_W(0x2380764u)=0;
            else if(STATUS_S(0x238078au))native_launcher_usb_panel_gate(0);
            else native_launcher_usb_panel_gate(1);
            STATUS_W(0x2380820u)=~0u;return 0;
        }
        native_launcher_usb_panel_gate(0);
        if(x-30u<=18u && STATUS_W(0x2380820u)==1){
            volatile DC *dc=status_instant_dc(window);
            status_sub(dc,30,0,19,20,0x21d55c0u,30,0);status_end_instant(dc);
            status_restore_focus_and_screen();
            native_gui_PostMessage((int)STATUS_W(0x2380808u),0x7fc,wp,lp);
            STATUS_W(0x2380808u)=0;STATUS_W(0x2380820u)=~0u;return 1;
        }
        if(x-50u<=19u && STATUS_W(0x2380820u)==2){
            volatile DC *dc=status_instant_dc(window);
            status_sub(dc,50,0,20,20,0x21d55c0u,50,0);status_end_instant(dc);
            native_gui_PostMessage((int)STATUS_W(0x2380808u),0x7fa,wp,lp);
            status_restore_focus_and_screen();
            STATUS_W(0x2380808u)=0;STATUS_W(0x2380820u)=~0u;return 1;
        }
        if(x-71u<=19u && STATUS_W(0x2380820u)==3){
            volatile DC *dc=status_instant_dc(window);
            status_image(dc,71,2,20,20,STATUS_W(0x22a6d8cu));status_end_instant(dc);
            status_restore_focus_and_screen();STATUS_W(0x2380808u)=0;
            if(STATUS_W(0x2380790u))native_gui_PostMessage((int)STATUS_W(0x22931e8u),0x7f9,wp,lp);
            STATUS_W(0x2380820u)=~0u;return 1;
        }
        if(x-92u<=30u && STATUS_W(0x2380820u)==4){
            STATUS_S(0x238078cu)=STATUS_S(0x238078cu)?0:1;
            native_gui_SendMessage((int)window,0x838,0,0);STATUS_W(0x2380828u)=1;
            if(!STATUS_W(0x2380790u)){
                short shown=STATUS_S(0x238078cu);
                if(!shown)(void)native_status_backend_42C30((unsigned)shown);
            }
            status_restore_focus_and_screen();STATUS_W(0x2380808u)=0;STATUS_W(0x2380820u)=~0u;return 1;
        }
        if(x-124u<=35u && STATUS_W(0x2380820u)==5){
            unsigned enabled=STATUS_W(0x2380768u)?0:1;
            STATUS_W(0x2380768u)=enabled;native_launcher_backlight_notify(enabled);
            status_restore_focus_and_screen();STATUS_W(0x2380808u)=0;STATUS_W(0x2380820u)=~0u;return 1;
        }
        status_restore_focus_and_screen();STATUS_W(0x2380808u)=0;STATUS_W(0x238080cu)=0;
        volatile DC *dc=status_instant_dc(window);status_restore_pressed(dc);status_end_instant(dc);
        return 0;
    }
    if(x-105u<=19u && (int)y>=(int)(STATUS_W(0x23806d8u)-20u) && STATUS_W(0x2380824u)==1){
        volatile DC *dc=status_instant_dc(window);
        status_image(dc,105,2,-19,20,STATUS_W(0x22a6d8cu));status_end_instant(dc);
        native_gui_SendMessage((int)STATUS_W(0x22931e8u),0x7f9,wp,lp);return 1;
    }
    if(x-124u<=35u && (int)y>=(int)(STATUS_W(0x23806d8u)-20u) && STATUS_W(0x2380824u)==2){
        unsigned enabled=STATUS_W(0x2380768u)?0:1;
        STATUS_W(0x2380768u)=enabled;native_launcher_backlight_notify(enabled);
    }
    volatile DC *dc=status_instant_dc(window);
    status_image(dc,105,2,-19,20,STATUS_W(0x22a6d8cu));status_end_instant(dc);
    unsigned previous=STATUS_W(0x2380808u);if(previous)native_gui_SetFocus(previous);
    STATUS_W(0x2380808u)=0;return 0;
}

static int status_key_up(unsigned key)
{
    if(!STATUS_W(0x238080cu))return 1;
    STATUS_W(0x238080cu)=0;native_gui_ReleaseCapture();
    if(!STATUS_S(0x238078au))native_gui_SetFocus(native_gui_desk_FirstVisible());
    switch(key){
    case 103:case 108:{
        if(STATUS_W(0x23807b0u))return 1;
        unsigned child=native_gui_GetDlgItem(STATUS_W(0x238066cu),230);
        unsigned count=(unsigned)native_gui_SendMessage((int)child,0xf18b,0,0);
        unsigned selected=(unsigned)native_gui_SendMessage((int)child,0xf19f,0,0);
        unsigned next;
        if(key==103)next=(selected?selected:count)-1u;
        else next=selected==count-1u?0:selected+1u;
        native_gui_SendMessage((int)child,0xf19e,next,0);break;
    }
    case 105:case 106:{
        if(STATUS_W(0x23807b0u))return 1;
        unsigned previous=STATUS_W(0x22a6dd4u),next;
        if(key==105)next=previous?STATUS_W(0x22a6dd4u)-1u:9u;
        else next=previous==9u?0u:STATUS_W(0x22a6dd4u)+1u;
        STATUS_W(0x22a6dd4u)=next;native_launcher_draw_tabs();
        unsigned window=STATUS_W(0x238066cu);
        unsigned category=STATUS_W(0x22a6dd4u);
        native_launcher_select_category(window,category,previous);break;
    }
    case 28:{
        unsigned blocked=STATUS_W(0x2380790u);
        if(!blocked)native_gui_SendMessage((int)STATUS_W(0x238066cu),0x120,0x700e6u,blocked);
        break;
    }
    case 1:if(!STATUS_W(0x2380790u))native_gui_SetFocus(native_gui_desk_FirstVisible());break;
    default:break;
    }
    return 0;
}

STATUS_FN(native_status_proc)
int native_status_proc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0x60:{
        STATUS_W(0x22a6d8cu)=0x21d6050u;
        _Alignas(4) time_settings_rtc_time time;
        _Alignas(4) time_settings_rtc_date date;
        native_rtc_GetCurrDateTime(&time,&date);
        STATUS_B(0x22a42bcu)=(unsigned char)(STATUS_B(0x22a42b4u)+1u);
        unsigned timer_result=0;
        if(!native_gui_desk_IsTimerInstalled((unsigned)window,13))timer_result=native_gui_SetTimer((unsigned)window,13,400);
        STATUS_W(0x23807b0u)=timer_result;break;
    }
    case 0x144:{
        if(!native_launcher_shell_visible())return 0;
        if(STATUS_W(0x2380780u))break;
        unsigned kind=STATUS_W(0x238077cu);
        if(kind==1u){
            if(STATUS_S(0x238078cu))goto timer_clock;
            if(!STATUS_W(0x2380814u))kind=0;
            native_gui_power_SelectStatusGraphic(kind);
            STATUS_W(0x2380814u)=STATUS_W(0x2380814u)?0:1;
        }
        if(!STATUS_S(0x238078cu)){status_draw_power((unsigned)window);break;}
timer_clock:
        native_gui_PostMessage(window,0x838,0,0);break;
    }
    case 0x834:{
        if(STATUS_W(0x2380780u))return 0;
        volatile DC *dc=status_instant_dc((unsigned)window);
        unsigned image=STATUS_W(0x2380778u)?0x21d58f0u:0x21d55c0u;
        status_sub(dc,0,0,29,20,image,0,0);status_end_instant(dc);break;
    }
    case 0x838:
        if(STATUS_W(0x2380780u))return 0;
        if(!STATUS_S(0x238078cu))status_draw_power((unsigned)window);
        else status_clock_message((unsigned)window);
        break;
    case 0x839:{
        if(!native_launcher_shell_visible())return 0;
        volatile DC *dc=status_instant_dc((unsigned)window);
        unsigned image=STATUS_W(0x2380768u)?0x21d58f0u:0x21d55c0u;
        status_sub(dc,124,0,35,20,image,124,0);status_end_instant(dc);break;
    }
    case 0xb1:status_paint((unsigned)window);break;
    case 1:status_pointer_down((unsigned)window,lp);break;
    case 2:if(status_pointer_up((unsigned)window,wp,lp))return 0;break;
    case 0x31:{
        STATUS_W(0x238080cu)=0;
        unsigned mode=STATUS_W(0x2380780u);
        volatile DC *dc=status_instant_dc((unsigned)window);
        if(mode){
            status_image(dc,105,2,-19,20,STATUS_W(0x22a6d8cu));status_end_instant(dc);return 0;
        }
        status_restore_pressed(dc);status_end_instant(dc);break;
    }
    case 2039:{
        static const unsigned images[10]={0x21d6050u,0x21d5cf0u,0x21d5d5cu,0x21d5dc8u,0x21d5e34u,0x21d5ea0u,0x21d5f0cu,0x21d5f78u,0x21d5fe4u,0x21d6050u};
        if(wp<=9u)STATUS_W(0x22a6d8cu)=images[wp];
        native_gui_InvalidateRect((unsigned)window,0,0);break;
    }
    case 0x10:{
        volatile DC *dc=status_instant_dc((unsigned)window);
        status_sub(dc,30,0,60,20,0x21d55c0u,30,0);status_end_instant(dc);
        STATUS_W(0x238080cu)=1;break;
    }
    case 0x12:if(status_key_up((unsigned short)wp))return 0;break;
    case 0x66:
        native_gui_KillTimer((unsigned)window,13);native_gui_DestroyMainWindow((unsigned)window);native_gui_PostQuitMessage((unsigned)window);break;
    default:break;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
