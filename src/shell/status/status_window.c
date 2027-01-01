/* SPDX-License-Identifier: Apache-2.0
 * Complete status procedure02040AAA..02041B90 including all ten local labels
 * reached through guarded ROM21E5998. Ordinary C, static draft, not installed.
 */
#include "native_status_messages.h"
#include "native_launcher_commands.h"
#include "native_shell_resources.h"
#include "native_shell_windows.h"
#include "native_retained_ram.h"
#include "native_launcher_selection.h"
#include "native_power_display_ram.h"
#include "native_launcher_state.h"
#include "native_screen_layout.h"
#include "native_launcher_resources.h"
#include "native_status_window.h"

/* Keep the intervening words at 0x2380810 and 0x238081c separate.
 * Normal and alternate layouts retain independent pressed indices. */
__attribute__((used,aligned(4),section(".bss.native_status_input")))
volatile struct {
    unsigned previous_window,key_held;
} native_status_input;
__attribute__((used,aligned(4),section(".bss.native_status_indicators")))
volatile struct {
    unsigned blink_phase,pointer_held;
} native_status_indicators;
__attribute__((used,aligned(4),section(".bss.native_status_hit")))
volatile struct {
    unsigned normal,alternate,clock_dirty;
} native_status_hit;
_Static_assert(sizeof(native_status_input)==8 && sizeof(native_status_indicators)==8 &&
               sizeof(native_status_hit)==12,"status strip state");

/* RTC writes the public SDK record. The refresh check compares hour
 * and minute together as a little-endian halfword, then samples each
 * field separately for rendering. Only the first two previous bytes
 * have been identified. Keep the following six bytes unassigned. */
__attribute__((used,aligned(4),section(".bss.native_status_clock_sample")))
union {
    time_settings_rtc_time rtc;
    volatile time_settings_rtc_time current;
    volatile unsigned short hour_minute;
} native_status_clock_sample;
__attribute__((used,aligned(2),section(".bss.native_status_clock_previous")))
volatile union {
    unsigned short hour_minute;
    struct { unsigned char hour,minute; } value;
} native_status_clock_previous;
__attribute__((used,aligned(4),section(".bss.native_status_clock_date")))
time_settings_rtc_date native_status_clock_date;
__attribute__((used,aligned(4),section(".bss.native_status_mode_icon")))
volatile unsigned native_status_mode_icon;
__attribute__((used,aligned(4),section(".bss.native_status_clock_hour")))
char native_status_clock_hour[4];
__attribute__((used,aligned(4),section(".bss.native_status_clock_minute")))
char native_status_clock_minute[4];
_Static_assert(sizeof(native_status_clock_sample)==8 && sizeof(native_status_clock_previous)==2 &&
               sizeof(native_status_clock_date)==6,"status snapshot extents");

STATUS_FN(native_launcher_shell_visible)
unsigned native_launcher_shell_visible(void)
{return native_launcher_shell_flag;}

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
    unsigned previous=native_status_input.previous_window;
    if(previous)native_gui_SetFocus(previous);
    native_gui_MemToScreen(0,0,0,0);
}

/* Caller already owns an instant DC. Reread the original shared field after
 * arbitrary GUI calls; do not cache it for the whole operation. */
static void status_restore_pressed(volatile DC *dc)
{
    unsigned pressed=native_status_hit.normal;
    if(pressed==0 && PWR_USB_OPEN==0){
        status_sub(dc,0,0,29,20,BBK_SHELL_IMAGE(status_normal),0,0);
        native_status_hit.normal=~0u;
    }else if(pressed==1){
        status_sub(dc,30,0,19,20,BBK_SHELL_IMAGE(status_normal),30,0);
        native_status_hit.normal=~0u;
    }else{
        pressed=native_status_hit.normal;
        if(pressed==2){
            status_sub(dc,50,0,20,20,BBK_SHELL_IMAGE(status_normal),50,0);
            native_status_hit.normal=~0u;
        }else if(pressed==3){
            status_image(dc,71,2,20,20,native_status_mode_icon);
            native_status_hit.normal=~0u;
        }
    }
}

static void status_draw_power(unsigned window)
{
    volatile DC *dc=status_instant_dc(window);
    status_sub(dc,92,0,30,20,BBK_SHELL_IMAGE(status_active),92,0);
    native_status_hit.clock_dirty=1;
    status_image(dc,97,6,19,10,PWR_DISPLAY.battery_image);
    status_end_instant(dc);
}

static void status_draw_clock_words(unsigned window)
{
    volatile DC *dc=status_instant_dc(window);
    TextLogFont *font=native_gui_SetHdcFont((int)dc,0);
    native_gui_TextOutLen((int)dc,94,4,(const signed char *)native_status_clock_hour,-1);
    native_gui_TextOutLen((int)dc,105,4,(const signed char *)LAUNCH_TEXT(colon),-1);
    native_gui_TextOutLen((int)dc,111,4,(const signed char *)native_status_clock_minute,-1);
    native_gui_DestroyLogFont(font);
    status_end_instant(dc);
}

static void status_clock_message(unsigned window)
{
    native_rtc_GetCurrDateTime(&native_status_clock_sample.rtc,&native_status_clock_date);
    if((BBK_RETAINED.clock_format>>7)==1u){
        unsigned previous=native_status_clock_previous.hour_minute;
        unsigned current=native_status_clock_sample.hour_minute;
        if(previous!=current || native_status_hit.clock_dirty!=0){
            native_status_hit.clock_dirty=0;
            unsigned format=native_status_clock_sample.current.hour<=9u?LAUNCH_TEXT(clock):LAUNCH_TEXT(decimal);
            unsigned hour=native_status_clock_sample.current.hour;
            /* Original formats the hour BEFORE reading the minute's format.
             * Keep these calls/volatile reads in their original order. */
            native_runtime_sprintf(native_status_clock_hour,(const char *)format,hour);
            format=native_status_clock_sample.current.minute<=9u?LAUNCH_TEXT(clock):LAUNCH_TEXT(decimal);
            unsigned minute=native_status_clock_sample.current.minute;
            native_runtime_sprintf(native_status_clock_minute,(const char *)format,minute);
            status_draw_clock_words(window);
            goto remember_time;
        }
    }
    if((BBK_RETAINED.clock_format>>7)==0u){
        native_status_hit.clock_dirty=1;
        if(native_status_clock_sample.current.second&1u){
            unsigned hour=native_status_clock_sample.current.hour;
            if(!hour)hour=12;
            else if(hour>12u)hour=(unsigned char)(native_status_clock_sample.current.hour-12u);
            else hour=native_status_clock_sample.current.hour;
            unsigned format=hour<=9u?LAUNCH_TEXT(clock):LAUNCH_TEXT(decimal);
            native_runtime_sprintf(native_status_clock_hour,(const char *)format,hour);
            format=native_status_clock_sample.current.minute<=9u?LAUNCH_TEXT(clock):LAUNCH_TEXT(decimal);
            unsigned minute=native_status_clock_sample.current.minute;
            native_runtime_sprintf(native_status_clock_minute,(const char *)format,minute);
            status_draw_clock_words(window);
        }else{
            volatile DC *dc=status_instant_dc(window);
            TextLogFont *font=native_gui_SetHdcFont((int)dc,0);
            native_gui_TextOutLen((int)dc,94,4,(const signed char *)LAUNCH_TEXT(blank),-1);
            unsigned text=native_status_clock_sample.current.hour>11u?LAUNCH_TEXT(pm):LAUNCH_TEXT(am);
            native_gui_TextOutLen((int)dc,97,4,(const signed char *)text,-1);
            native_gui_DestroyLogFont(font);status_end_instant(dc);
        }
    }
remember_time:
    native_status_clock_previous.value.hour=native_status_clock_sample.current.hour;
    native_status_clock_previous.value.minute=native_status_clock_sample.current.minute;
}

static void status_paint(unsigned window)
{
    volatile DC *dc=native_gui_BeginPaint(window);
    unsigned mode=PWR_DISPLAY.shell_mode;
    if(!mode){
        status_sub(dc,0,0,(int)STATUS_W(BBK_SCREEN_WIDTH_ADDR),20,BBK_SHELL_IMAGE(status_normal),0,0);
        native_status_hit.clock_dirty=1;
        status_sub(dc,71,2,20,18,native_status_mode_icon,0,0);
        native_gui_PostMessage((int)window,STATUS_REDRAW_START,mode,mode);
        native_gui_PostMessage((int)window,STATUS_REDRAW_POWER_OR_CLOCK,mode,mode);
        native_gui_PostMessage((int)window,STATUS_REDRAW_BACKLIGHT,mode,mode);
    }else{
        status_sub(dc,0,0,160,20,BBK_SHELL_IMAGE(status_clock_bar),0,0);
        status_sub(dc,105,2,20,18,native_status_mode_icon,0,0);
        status_sub(dc,124,0,35,20,BBK_SHELL_IMAGE(status_normal),124,0);
        unsigned image=PWR_LIGHT.backlight.word?BBK_SHELL_IMAGE(status_active):BBK_SHELL_IMAGE(status_normal);
        status_sub(dc,124,0,35,20,image,124,0);
    }
    native_gui_EndPaint(window,dc);
}

static void status_pointer_down(unsigned window,unsigned lp)
{
    native_status_indicators.pointer_held=1;
    native_gui_SetCapture(window);
    unsigned x=(unsigned short)lp;
    unsigned mode=PWR_DISPLAY.shell_mode;
    if(!mode){
        volatile DC *dc=status_instant_dc(window);
        if(x<=28u){
            native_status_hit.normal=mode;
            status_sub(dc,0,0,29,20,BBK_SHELL_IMAGE(start_pressed),0,0);
        }else if(x-30u<=18u){
            status_sub(dc,30,0,19,20,BBK_SHELL_IMAGE(status_active),30,0);native_status_hit.normal=1;
        }else if(x-50u<=19u){
            status_sub(dc,50,0,20,20,BBK_SHELL_IMAGE(status_active),50,0);native_status_hit.normal=2;
        }else if(x-71u<=19u){
            status_sub(dc,71,0,20,20,BBK_SHELL_IMAGE(status_active),71,0);native_status_hit.normal=3;
        }else if(x-92u<=30u)native_status_hit.normal=4;
        else if(x-124u<=35u)native_status_hit.normal=5;
        else native_status_hit.normal=~0u;
        status_end_instant(dc);
    }else if(x-105u<=19u){
        volatile DC *dc=status_instant_dc(window);
        status_image(dc,105,2,-19,20,BBK_SHELL_IMAGE(mode_default));
        status_end_instant(dc);native_status_hit.alternate=1;
    }else if(x-124u<=35u)native_status_hit.alternate=2;
    else native_status_hit.alternate=~0u;
}

/* Return1 only for the original immediate zero-return branches; return0
 * means the main procedure must still call DefaultMainWinProc. */
static int status_pointer_up(unsigned window,unsigned wp,unsigned lp)
{
    native_status_input.previous_window=native_gui_desk_FirstVisible();
    native_gui_ReleaseCapture();
    (void)native_gui_GetWindowCaption(native_status_input.previous_window);
    if(!native_status_indicators.pointer_held){native_launcher_usb_panel_gate(0);return 1;}
    native_status_indicators.pointer_held=0;
    unsigned x=(unsigned short)lp,y=lp>>16;
    if(!PWR_DISPLAY.shell_mode){
        if(x<=28u && native_status_hit.normal==0){
            unsigned pending=PWR_LIGHT.pending;
            if(pending)PWR_LIGHT.pending=0;
            else if(PWR_USB_OPEN)native_launcher_usb_panel_gate(0);
            else native_launcher_usb_panel_gate(1);
            native_status_hit.normal=~0u;return 0;
        }
        native_launcher_usb_panel_gate(0);
        if(x-30u<=18u && native_status_hit.normal==1){
            volatile DC *dc=status_instant_dc(window);
            status_sub(dc,30,0,19,20,BBK_SHELL_IMAGE(status_normal),30,0);status_end_instant(dc);
            status_restore_focus_and_screen();
            native_gui_PostMessage((int)native_status_input.previous_window,BBK_MSG_SETTING,wp,lp);
            native_status_input.previous_window=0;native_status_hit.normal=~0u;return 1;
        }
        if(x-50u<=19u && native_status_hit.normal==2){
            volatile DC *dc=status_instant_dc(window);
            status_sub(dc,50,0,20,20,BBK_SHELL_IMAGE(status_normal),50,0);status_end_instant(dc);
            native_gui_PostMessage((int)native_status_input.previous_window,BBK_MSG_SPEAK,wp,lp);
            status_restore_focus_and_screen();
            native_status_input.previous_window=0;native_status_hit.normal=~0u;return 1;
        }
        if(x-71u<=19u && native_status_hit.normal==3){
            volatile DC *dc=status_instant_dc(window);
            status_image(dc,71,2,20,20,native_status_mode_icon);status_end_instant(dc);
            status_restore_focus_and_screen();native_status_input.previous_window=0;
            if(native_launcher_program_active)native_gui_PostMessage((int)BBK_PINNED_WINDOW,BBK_MSG_IME,wp,lp);
            native_status_hit.normal=~0u;return 1;
        }
        if(x-92u<=30u && native_status_hit.normal==4){
            PWR_ALT_DISPLAY=PWR_ALT_DISPLAY?0:1;
            native_gui_SendMessage((int)window,STATUS_REDRAW_POWER_OR_CLOCK,0,0);native_status_hit.clock_dirty=1;
            if(!native_launcher_program_active){
                short shown=PWR_ALT_DISPLAY;
                if(!shown)(void)native_status_backend_42C30((unsigned)shown);
            }
            status_restore_focus_and_screen();native_status_input.previous_window=0;native_status_hit.normal=~0u;return 1;
        }
        if(x-124u<=35u && native_status_hit.normal==5){
            unsigned enabled=PWR_LIGHT.backlight.word?0:1;
            PWR_LIGHT.backlight.word=enabled;native_launcher_backlight_notify(enabled);
            status_restore_focus_and_screen();native_status_input.previous_window=0;native_status_hit.normal=~0u;return 1;
        }
        status_restore_focus_and_screen();native_status_input.previous_window=0;native_status_input.key_held=0;
        volatile DC *dc=status_instant_dc(window);status_restore_pressed(dc);status_end_instant(dc);
        return 0;
    }
    if(x-105u<=19u && (int)y>=(int)(STATUS_W(BBK_SCREEN_HEIGHT_ADDR)-20u) && native_status_hit.alternate==1){
        volatile DC *dc=status_instant_dc(window);
        status_image(dc,105,2,-19,20,native_status_mode_icon);status_end_instant(dc);
        native_gui_SendMessage((int)BBK_PINNED_WINDOW,BBK_MSG_IME,wp,lp);return 1;
    }
    if(x-124u<=35u && (int)y>=(int)(STATUS_W(BBK_SCREEN_HEIGHT_ADDR)-20u) && native_status_hit.alternate==2){
        unsigned enabled=PWR_LIGHT.backlight.word?0:1;
        PWR_LIGHT.backlight.word=enabled;native_launcher_backlight_notify(enabled);
    }
    volatile DC *dc=status_instant_dc(window);
    status_image(dc,105,2,-19,20,native_status_mode_icon);status_end_instant(dc);
    unsigned previous=native_status_input.previous_window;if(previous)native_gui_SetFocus(previous);
    native_status_input.previous_window=0;return 0;
}

static int status_key_up(unsigned key)
{
    if(!native_status_input.key_held)return 1;
    native_status_input.key_held=0;native_gui_ReleaseCapture();
    if(!PWR_USB_OPEN)native_gui_SetFocus(native_gui_desk_FirstVisible());
    switch(key){
    case BBK_SCANCODE_CURSORBLOCKUP:case BBK_SCANCODE_CURSORBLOCKDOWN:{
        if(native_launcher_image_source)return 1;
        unsigned child=native_gui_GetDlgItem(BBK_HOME_WINDOW,LAUNCHER_LIST_ID);
        unsigned count=(unsigned)native_gui_SendMessage((int)child,BBK_MSG_LB_GETCOUNT,0,0);
        unsigned selected=(unsigned)native_gui_SendMessage((int)child,BBK_MSG_LB_GETCARETINDEX,0,0);
        unsigned next;
        if(key==BBK_SCANCODE_CURSORBLOCKUP)next=(selected?selected:count)-1u;
        else next=selected==count-1u?0:selected+1u;
        native_gui_SendMessage((int)child,BBK_MSG_LB_SETCARETINDEX,next,0);break;
    }
    case BBK_SCANCODE_CURSORBLOCKLEFT:case BBK_SCANCODE_CURSORBLOCKRIGHT:{
        if(native_launcher_image_source)return 1;
        unsigned previous=native_launcher_category,next;
        if(key==BBK_SCANCODE_CURSORBLOCKLEFT)next=previous?native_launcher_category-1u:9u;
        else next=previous==9u?0u:native_launcher_category+1u;
        native_launcher_category=next;native_launcher_draw_tabs();
        unsigned window=BBK_HOME_WINDOW;
        unsigned category=native_launcher_category;
        native_launcher_select_category(window,category,previous);break;
    }
    case BBK_SCANCODE_ENTER:{
        unsigned blocked=native_launcher_program_active;
        if(!blocked)native_gui_SendMessage((int)BBK_HOME_WINDOW,BBK_MSG_COMMAND,LAUNCHER_LIST_CLICK,blocked);
        break;
    }
    case BBK_SCANCODE_ESCAPE:if(!native_launcher_program_active)native_gui_SetFocus(native_gui_desk_FirstVisible());break;
    default:break;
    }
    return 0;
}

STATUS_FN(native_status_proc)
int native_status_proc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case BBK_MSG_CREATE:{
        native_status_mode_icon=BBK_SHELL_IMAGE(mode_default);
        _Alignas(4) time_settings_rtc_time time;
        _Alignas(4) time_settings_rtc_date date;
        native_rtc_GetCurrDateTime(&time,&date);
        native_status_clock_previous.value.hour=(unsigned char)(native_status_clock_sample.current.hour+1u);
        if(!native_gui_desk_IsTimerInstalled((unsigned)window,STATUS_TIMER_ID))
            (void)native_gui_SetTimer((unsigned)window,STATUS_TIMER_ID,STATUS_TIMER_INTERVAL);
        /* Both original paths clear R4 (0x2040b7c, 0x2040b8c) before
         * storing it to the launcher image source at 0x23807b0. */
        native_launcher_image_source=0;break;
    }
    case DESK_MSG_TIMER:{
        if(!native_launcher_shell_visible())return 0;
        if(PWR_DISPLAY.shell_mode)break;
        unsigned kind=PWR_DISPLAY.blink_enabled;
        if(kind==1u){
            if(PWR_ALT_DISPLAY)goto timer_clock;
            if(!native_status_indicators.blink_phase)kind=0;
            native_gui_power_SelectStatusGraphic(kind);
            native_status_indicators.blink_phase=native_status_indicators.blink_phase?0:1;
        }
        if(!PWR_ALT_DISPLAY){status_draw_power((unsigned)window);break;}
timer_clock:
        native_gui_PostMessage(window,STATUS_REDRAW_POWER_OR_CLOCK,0,0);break;
    }
    case STATUS_REDRAW_START:{
        if(PWR_DISPLAY.shell_mode)return 0;
        volatile DC *dc=status_instant_dc((unsigned)window);
        unsigned image=PWR_DISPLAY.usb_image_active?BBK_SHELL_IMAGE(status_active):BBK_SHELL_IMAGE(status_normal);
        status_sub(dc,0,0,29,20,image,0,0);status_end_instant(dc);break;
    }
    case STATUS_REDRAW_POWER_OR_CLOCK:
        if(PWR_DISPLAY.shell_mode)return 0;
        if(!PWR_ALT_DISPLAY)status_draw_power((unsigned)window);
        else status_clock_message((unsigned)window);
        break;
    case STATUS_REDRAW_BACKLIGHT:{
        if(!native_launcher_shell_visible())return 0;
        volatile DC *dc=status_instant_dc((unsigned)window);
        unsigned image=PWR_LIGHT.backlight.word?BBK_SHELL_IMAGE(status_active):BBK_SHELL_IMAGE(status_normal);
        status_sub(dc,124,0,35,20,image,124,0);status_end_instant(dc);break;
    }
    case BBK_MSG_PAINT:status_paint((unsigned)window);break;
    case BBK_MSG_LBUTTONDOWN:status_pointer_down((unsigned)window,lp);break;
    case BBK_MSG_LBUTTONUP:if(status_pointer_up((unsigned)window,wp,lp))return 0;break;
    case BBK_MSG_KILLFOCUS:{
        native_status_input.key_held=0;
        unsigned mode=PWR_DISPLAY.shell_mode;
        volatile DC *dc=status_instant_dc((unsigned)window);
        if(mode){
            status_image(dc,105,2,-19,20,native_status_mode_icon);status_end_instant(dc);return 0;
        }
        status_restore_pressed(dc);status_end_instant(dc);break;
    }
    case BBK_MSG_IMECHANGE:{
        static const unsigned images[10]={BBK_SHELL_IMAGE(mode_default),BBK_SHELL_IMAGE(mode_1),BBK_SHELL_IMAGE(mode_2),BBK_SHELL_IMAGE(mode_3),BBK_SHELL_IMAGE(mode_4),BBK_SHELL_IMAGE(mode_5),BBK_SHELL_IMAGE(mode_6),BBK_SHELL_IMAGE(mode_7),BBK_SHELL_IMAGE(mode_8),BBK_SHELL_IMAGE(mode_default)};
        if(wp<=9u)native_status_mode_icon=images[wp];
        native_gui_InvalidateRect((unsigned)window,0,0);break;
    }
    case BBK_MSG_KEYDOWN:{
        volatile DC *dc=status_instant_dc((unsigned)window);
        status_sub(dc,30,0,60,20,BBK_SHELL_IMAGE(status_normal),30,0);status_end_instant(dc);
        native_status_input.key_held=1;break;
    }
    case BBK_MSG_KEYUP:if(status_key_up((unsigned short)wp))return 0;break;
    case BBK_MSG_CLOSE:
        native_gui_KillTimer((unsigned)window,STATUS_TIMER_ID);native_gui_DestroyMainWindow((unsigned)window);native_gui_PostQuitMessage((unsigned)window);break;
    default:break;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
