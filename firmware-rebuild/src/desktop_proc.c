/* Factory desktop procedure, including real callbacks, queues and class calls. */
#include "native_desktop_caret.h"
#include "native_desktop_requests.h"
#define TIMER_WORD(lp,field) W32((lp),offsetof(struct NativeTimerRequest,field))
#include "desktop_abi.h"
#include "native_desktop_messages.h"
#include "native_recovered_calls.h"
FN(native_gui_desktop_proc)
int native_gui_desktop_proc(int sdk_window,int sdk_message,u32 wp,u32 lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    u32 window=(u32)sdk_window; u32 message=(u32)sdk_message;

    DeskProc preprocessor=(DeskProc)native_gui_desk_preprocessor;
    if(preprocessor && !preprocessor(window,message,wp,lp))return 0;
    if(message==0x7fe){
        u32 next=native_gui_desk_FirstVisible();if(!native_gui_desk_IsExcluded(next))native_gui_PostMessage(next,message,0,0);return 0;
    }
    if(message-DESK_MSG_FIRSTWINDOWMSG<=DESK_MSG_LASTWINDOWMSG-DESK_MSG_FIRSTWINDOWMSG)return native_gui_desk_Manager(message,wp,lp);
    if(message==DESK_MSG_CHAR && native_gui_desk_active){native_gui_PostMessage(native_gui_desk_active,message,wp,lp);return 0;}
    if(message-DESK_MSG_FIRSTKEYMSG<=DESK_MSG_LASTKEYMSG-DESK_MSG_FIRSTKEYMSG){
        u32 menu=native_gui_desk_menu;
        if(!menu || native_gui_desk_MenuDispatch(menu,message,wp,lp))return native_gui_desk_Keyboard(message,wp,lp);
    }
    if(message-DESK_MSG_FIRSTMOUSEMSG<=DESK_MSG_LASTMOUSEMSG-DESK_MSG_FIRSTMOUSEMSG){
        unsigned x=(unsigned short)lp,y=lp>>16;u32 menu=native_gui_desk_menu;
        if(!menu || native_gui_desk_MenuDispatch(menu,message,x,y))return native_gui_desk_Mouse(message,wp,(int)x,(int)y);
    }
    if(message==DESK_MSG_COMMAND)return 0;
    switch(message){
    case DESK_MSG_STARTSESSION:
        native_gui_desk_InitBackground();if(native_gui_desk_private_dc)native_gui_DeletePrivateDC((void*)native_gui_desk_private_dc);
        native_gui_desk_private_dc=(u32)native_gui_CreatePrivateDC(0);native_gui_desk_bitmap_payload.pixels=0;return 0;
    case DESK_MSG_ENDSESSION:
        if(native_gui_z_normal.count+native_gui_z_topmost.count)return 0;
        if(native_gui_desk_bitmap_payload.pixels)native_gui_UnloadBitmap((u32)&native_gui_desk_bitmap_payload);
        native_gui_DeletePrivateDC((void*)native_gui_desk_private_dc);native_gui_desk_private_dc=0;native_gui_PostQuitMessage(0);return 1;
    case DESK_MSG_PAINT:
        native_gui_desk_CloseMenu();native_gui_SendMessage(0,DESK_MSG_ERASEDESKTOP,0,0);
        for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 other=n->window;
            if(KIND(other)!=DESKTOP_CONTROL_KIND && DRAWABLE(other)){native_gui_SendMessage(other,DESK_MSG_NCPAINT,0,0);native_gui_InvalidateRect(n->window,0,1);}}
        for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 other=n->window;
            if(KIND(other)!=DESKTOP_CONTROL_KIND && DRAWABLE(other)){native_gui_SendMessage(other,DESK_MSG_NCPAINT,0,0);native_gui_InvalidateRect(n->window,0,1);}}
        return 0;
    case DESK_SET_TIMER:
        if(!native_gui_desk_tick_previous)native_gui_desk_tick_previous=native_gui_desk_tick_now;
        return native_gui_desk_SetTimer(TIMER_WORD(lp,window),TIMER_WORD(lp,id),(int)TIMER_WORD(lp,ticks));
    case DESK_KILL_TIMER:return native_gui_desk_KillTimer(TIMER_WORD(lp,window),TIMER_WORD(lp,id));
    case DESK_RESET_TIMER:return native_gui_desk_ResetTimer(TIMER_WORD(lp,window),TIMER_WORD(lp,id),(int)TIMER_WORD(lp,ticks));
    case DESK_POST_BROADCAST:return native_gui_desk_PostBroadcast(lp);
    case DESK_MSG_REGISTERWNDCLASS:return (u32)native_gui_class_register((volatile struct native_gui_class_info*)lp);
    case DESK_MSG_UNREGISTERWNDCLASS:return (u32)native_gui_class_unregister(lp);
    case DESK_MSG_NEWCTRLINSTANCE:native_gui_desk_AttachChild(wp,lp);return 0;
    case DESK_MSG_REMOVECTRLINSTANCE:return native_gui_desk_DetachChild(wp,lp)?0:0xffffffffu;
    case DESK_MSG_GETCTRLCLASSINFO:return native_gui_class_lookup(lp);
    case DESK_MSG_CTRLCLASSDATAOP:return (u32)native_gui_class_info(wp,(volatile struct native_gui_class_info*)lp);
    case DESK_MSG_REGISTERKEYHOOK:return native_gui_desk_RegisterFilter(wp,(native_proc4)lp);
    case DESK_MSG_REGISTERMOUSEHOOK:return native_gui_desk_RegisterInputFilter(wp,(native_proc4)lp);
    case DESK_MSG_UNREGISTERHOOK:return native_gui_desk_UnregisterFilter(wp);
    case DESK_MSG_IME_REGISTER:return native_gui_desk_Pin(wp);
    case DESK_MSG_IME_UNREGISTER:return native_gui_desk_Unpin(wp);
    case DESK_MSG_IME_SETSTATUS:return native_gui_desk_PinnedDialog(wp,lp);
    case DESK_MSG_IME_GETSTATUS:return native_gui_desk_PinnedAction(wp);
    case DESK_MSG_TIMEOUT:native_gui_BroadcastMessage(DESK_MSG_IDLE,wp,0);return 0;
    case DESK_MSG_TIMER:{
        if(native_gui_desk_timer_enabled){u32 current=native_gui_desk_tick_now;u32 earlier=native_gui_desk_tick_previous;native_gui_desk_AdvanceTimers(current-earlier);}
        u32 now=native_gui_desk_tick_now;native_gui_desk_tick_previous=now;
        u32 previous=native_gui_desk_tick_last;if(now<previous+10u)return 0;
        native_gui_desk_tick_accum=native_gui_desk_tick_accum+(now-previous);native_gui_desk_tick_last=now;
        u32 owner=DESK_CARET_WINDOW;
        if(owner && native_gui_internal_MainWindow(owner)==native_gui_desk_active &&
           native_gui_desk_tick_accum>=DESK_CARET_INTERVAL){
            native_gui_PostMessage(DESK_CARET_WINDOW,DESK_CARET_BLINK,0,0);
            native_gui_desk_tick_accum=0;
        }
        return 0;
    }
    default:return 0;
    }
}

__attribute__((used,aligned(1),section(".bss.native_gui_desk_timer_enabled")))
__typeof__(native_gui_desk_timer_enabled) native_gui_desk_timer_enabled;
_Static_assert(sizeof(native_gui_desk_timer_enabled)==1,"native_gui_desk_timer_enabled RAM extent");

__attribute__((used,aligned(4),section(".bss.native_gui_desk_tick_previous")))
__typeof__(native_gui_desk_tick_previous) native_gui_desk_tick_previous;
_Static_assert(sizeof(native_gui_desk_tick_previous)==4,"native_gui_desk_tick_previous RAM extent");

__attribute__((used,aligned(4),section(".bss.native_gui_desk_private_dc")))
__typeof__(native_gui_desk_private_dc) native_gui_desk_private_dc;
_Static_assert(sizeof(native_gui_desk_private_dc)==4,"native_gui_desk_private_dc RAM extent");

__attribute__((used,aligned(4),section(".bss.native_gui_desk_tick_accum")))
__typeof__(native_gui_desk_tick_accum) native_gui_desk_tick_accum;
_Static_assert(sizeof(native_gui_desk_tick_accum)==4,"native_gui_desk_tick_accum RAM extent");

__attribute__((used,aligned(4),section(".bss.native_gui_desk_tick_last")))
__typeof__(native_gui_desk_tick_last) native_gui_desk_tick_last;
_Static_assert(sizeof(native_gui_desk_tick_last)==4,"native_gui_desk_tick_last RAM extent");
