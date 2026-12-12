/* Factory desktop procedure, including real callbacks, queues and class calls. */
#include "desktop_abi.h"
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
    if(message-0xf0u<=31)return native_gui_desk_Manager(message,wp,lp);
    if(message==0x11 && native_gui_desk_active){native_gui_PostMessage(native_gui_desk_active,message,wp,lp);return 0;}
    if(message-0x10u<=15){
        u32 menu=native_gui_desk_menu;
        if(!menu || native_gui_desk_MenuDispatch(menu,message,wp,lp))return native_gui_desk_Keyboard(message,wp,lp);
    }
    if(message-1u<=14){
        unsigned x=(unsigned short)lp,y=lp>>16;u32 menu=native_gui_desk_menu;
        if(!menu || native_gui_desk_MenuDispatch(menu,message,x,y))return native_gui_desk_Mouse(message,wp,(int)x,(int)y);
    }
    if(message==0x120)return 0;
    switch(message){
    case 0xd0:
        native_gui_desk_InitBackground();if(native_gui_desk_private_dc)native_gui_DeletePrivateDC((void*)native_gui_desk_private_dc);
        native_gui_desk_private_dc=(u32)native_gui_CreatePrivateDC(0);native_gui_desk_bitmap_enabled=0;return 0;
    case 0xd2:
        if(native_gui_z_normal.count+native_gui_z_topmost.count)return 0;
        if(native_gui_desk_bitmap_enabled)native_gui_UnloadBitmap((u32)native_gui_desk_bitmap_payload);
        native_gui_DeletePrivateDC((void*)native_gui_desk_private_dc);native_gui_desk_private_dc=0;native_gui_PostQuitMessage(0);return 1;
    case 0xb1:
        native_gui_desk_CloseMenu();native_gui_SendMessage(0,0xe0,0,0);
        for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 other=n->window;
            if(KIND(other)!=0x12 && DRAWABLE(other)){native_gui_SendMessage(other,0xb2,0,0);native_gui_InvalidateRect(n->window,0,1);}}
        for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 other=n->window;
            if(KIND(other)!=0x12 && DRAWABLE(other)){native_gui_SendMessage(other,0xb2,0,0);native_gui_InvalidateRect(n->window,0,1);}}
        return 0;
    case 0x162:
        if(!native_gui_desk_tick_previous)native_gui_desk_tick_previous=native_gui_desk_tick_now;
        return native_gui_desk_SetTimer(W32(lp,0),W32(lp,4),(int)W32(lp,8));
    case 0x163:return native_gui_desk_KillTimer(W32(lp,0),W32(lp,4));
    case 0x164:return native_gui_desk_ResetTimer(W32(lp,0),W32(lp,4),(int)W32(lp,8));
    case 0x166:return native_gui_desk_PostBroadcast(lp);
    case 0x167:return (u32)native_gui_class_register((volatile struct native_gui_class_info*)lp);
    case 0x168:return (u32)native_gui_class_unregister(lp);
    case 0x169:native_gui_desk_AttachChild(wp,lp);return 0;
    case 0x16a:return native_gui_desk_DetachChild(wp,lp)?0:0xffffffffu;
    case 0x16b:return native_gui_class_lookup(lp);
    case 0x16c:return (u32)native_gui_class_info(wp,(volatile struct native_gui_class_info*)lp);
    case 0x16d:return native_gui_desk_RegisterFilter(wp,lp);
    case 0x16e:return native_gui_desk_RegisterInputFilter(wp,lp);
    case 0x16f:return native_gui_desk_UnregisterFilter(wp);
    case 0x151:return native_gui_desk_Pin(wp);
    case 0x152:return native_gui_desk_Unpin(wp);
    case 0x156:return native_gui_desk_PinnedDialog(wp,lp);
    case 0x157:return native_gui_desk_PinnedAction(wp);
    case 0x143:native_gui_BroadcastMessage(0x142,wp,0);return 0;
    case 0x144:{
        if(native_gui_desk_timer_enabled){u32 current=native_gui_desk_tick_now;u32 earlier=native_gui_desk_tick_previous;native_gui_desk_AdvanceTimers(current-earlier);}
        u32 now=native_gui_desk_tick_now;native_gui_desk_tick_previous=now;
        u32 previous=native_gui_desk_tick_last;if(now<previous+10u)return 0;
        native_gui_desk_tick_accum=native_gui_desk_tick_accum+(now-previous);native_gui_desk_tick_last=now;
        u32 help=native_gui_desk_help_window;
        if(help && native_gui_internal_MainWindow(help)==native_gui_desk_active && native_gui_desk_tick_accum>=native_gui_desk_help_timeout){
            native_gui_PostMessage(native_gui_desk_help_window,0x145,0,0);native_gui_desk_tick_accum=0;}
        return 0;
    }
    default:return 0;
    }
}
