/* SPDX-License-Identifier: Apache-2.0
 * Default window handling and menu tracking.
 */
#include "native_gui_message_calls.h"
#include "native_gui_menu_popup.h"
#include "native_window_fields.h"
#include "native_default_window_protocol.h"
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
#define HALF(a) (*(volatile short*)(a))
/* Layout fills right and bottom, and paint manages saved. Keep these
 * three words untouched while opening either kind of tracking session. */
#define TRACK_WORD(base,field) WORD((base)+offsetof(native_gui_menu_track,field))
_Static_assert(offsetof(native_gui_menu_track,left)==0 && offsetof(native_gui_menu_track,top)==4 &&
               offsetof(native_gui_menu_track,window)==32 && offsetof(native_gui_menu_track,flags)==36,
               "tracking bounds, owner and flags");
/* Shared callback state populated by the startup data copy. */
struct NativeForwardedEvent {
    unsigned window,message,wparam,lparam;
};
__attribute__((used,aligned(4),section(".bss.native_gui_default_forwarded")))
volatile struct NativeForwardedEvent native_gui_default_forwarded;
_Static_assert(sizeof(native_gui_default_forwarded)==16,"native_gui_default_forwarded bytes");
_Static_assert(__builtin_offsetof(struct NativeForwardedEvent,window)==0,"window");
_Static_assert(__builtin_offsetof(struct NativeForwardedEvent,message)==4,"message");
_Static_assert(__builtin_offsetof(struct NativeForwardedEvent,wparam)==8,"wparam");
_Static_assert(__builtin_offsetof(struct NativeForwardedEvent,lparam)==12,"lparam");
#include "native_runtime_bytes.h"
extern unsigned native_gui_internal_MainWindow(unsigned);
extern unsigned native_gui_GetFocusChild(unsigned);
extern unsigned native_gui_GetNextDlgTabItem(unsigned,unsigned,unsigned);
extern unsigned native_gui_block_alloc(unsigned);
#include "native_gui_heap_storage.h"
#include "native_gui_menu_lifecycle.h"
static inline void copy_menu_item_rect(unsigned w,int at,int *rect)
{
    T_GUI_Rect actual;
    if(native_gui_GetMenuBarItemRect((int)w,at,&actual)){
        rect[0]=actual.left;rect[1]=actual.top;rect[2]=actual.right;rect[3]=actual.bottom;
    }
}
#include "native_gui_window_calls.h"
#include "native_gui_caret_dialog.h"

FN(native_gui_after_cleanup)
void native_gui_after_cleanup(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    native_gui_default_forwarded.window=window;native_gui_default_forwarded.message=message;
    native_gui_default_forwarded.wparam=wp;native_gui_default_forwarded.lparam=lp;
}
FN(native_gui_update_client_state)
unsigned native_gui_update_client_state(unsigned window)
{
    struct NativeWindowBox rectangles[2];
    native_runtime_memcpy((unsigned)rectangles,GUI_WINDOW_ADDR(window,outer),sizeof(rectangles[0]));
    native_runtime_memcpy((unsigned)(rectangles+1),GUI_WINDOW_ADDR(window,client),sizeof(rectangles[0]));
    if((unsigned)native_gui_SendMessage(window,DEFAULT_MSG_SIZECHANGED,(unsigned)rectangles,(unsigned)(rectangles+1)))
        return native_runtime_memcpy(GUI_WINDOW_ADDR(window,client),(unsigned)(rectangles+1),sizeof(rectangles[0]));
    return 0;
}
FN(native_gui_backend_TrackPopupMenu)
unsigned native_gui_backend_TrackPopupMenu(unsigned menu,unsigned flags,int x,int y,unsigned owner)
{
    native_gui_SendMessage(0,DEFAULT_MSG_CLOSEMENU,0,1);
    unsigned context=native_gui_block_alloc((unsigned)&native_gui_menu_tracking_pool);
    TRACK_WORD(context,left)=(unsigned)x;
    TRACK_WORD(context,top)=(unsigned)y;
    TRACK_WORD(context,menu)=menu;
    TRACK_WORD(context,menu_bar)=0;
    TRACK_WORD(context,bar_index)=~0u;
    TRACK_WORD(context,selected)=0;
    TRACK_WORD(context,window)=owner;
    TRACK_WORD(context,flags)=flags;
    TRACK_WORD(context,next)=0;
    TRACK_WORD(context,previous)=0;
    if(HALF(menu)==2)return (unsigned)native_gui_SendMessage(0,DEFAULT_MSG_TRACKPOPUPMENU,0,context);
    return (unsigned)-3;
}
FN(native_gui_backend_TrackMenuBar)
unsigned native_gui_backend_TrackMenuBar(unsigned window,int index)
{
    unsigned menu=(unsigned)native_gui_GetMenu((int)window);
    if(!menu)return (unsigned)-3;
    unsigned item=(unsigned)native_gui_GetSubMenu((int)menu,index);
    if(!item)return (unsigned)-3;
    native_gui_SendMessage(0,DEFAULT_MSG_CLOSEMENU,0,1);
    unsigned context=native_gui_block_alloc((unsigned)&native_gui_menu_tracking_pool);
    int rect[4];
    copy_menu_item_rect(window,index,rect);
    native_gui_WindowToScreen((int)window,rect,rect+3);
    unsigned x=(unsigned)rect[0]-(unsigned)(native_gui_messagebox_GetMainWinMetrics(14)>>1);
    TRACK_WORD(context,left)=x;
    TRACK_WORD(context,top)=(unsigned)rect[3];
    TRACK_WORD(context,menu)=item;
    TRACK_WORD(context,menu_bar)=menu;
    TRACK_WORD(context,bar_index)=(unsigned)index;
    TRACK_WORD(context,selected)=0;
    TRACK_WORD(context,window)=window;
    TRACK_WORD(context,flags)=0;
    TRACK_WORD(context,next)=0;
    TRACK_WORD(context,previous)=0;
    native_gui_HiliteMenuBarItem((int)window,index,0);
    native_gui_SetInstantPaint(1);native_gui_HiliteMenuBarItem((int)window,index,2);native_gui_SetInstantPaint(0);
    native_gui_SendMessage(window,DEFAULT_MSG_ACTIVEMENU,(unsigned)index,item);
    return (unsigned)native_gui_SendMessage(0,DEFAULT_MSG_TRACKPOPUPMENU,0,context);
}
FN(native_gui_default_10_1f)
unsigned native_gui_default_10_1f(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    if((message==DEFAULT_MSG_KEYDOWN || message==DEFAULT_MSG_CHAR || message==DEFAULT_MSG_KEYUP) && window) {
        if(message==DEFAULT_MSG_KEYDOWN && wp==DEFAULT_SCANCODE_TAB) {
            unsigned anchor=0,child=WORD(GUI_WINDOW_ADDR(window,first_child));
            if(!child) {
                if(WORD(GUI_WINDOW_ADDR(window,menu)))native_gui_SendMessage(window,DEFAULT_MSG_SYSKEYUP,0,0);
                return 0;
            }
            while(WORD(GUI_WINDOW_ADDR(child,link.control.next))) {
                if((WORD(GUI_WINDOW_ADDR(child,style))&(DEFAULT_WS_VISIBLE|DEFAULT_WS_DISABLED|DEFAULT_WS_TABSTOP))==
                   (DEFAULT_WS_VISIBLE|DEFAULT_WS_TABSTOP)) {anchor=child;break;}
                child=WORD(GUI_WINDOW_ADDR(child,link.control.next));
            }
            unsigned focused=native_gui_GetFocusChild(window);
            if(focused && ((unsigned)native_gui_SendMessage(focused,DEFAULT_MSG_GETDLGCODE,0,0)&DEFAULT_DLGCODE_WANTTAB))return 0;
            unsigned next=native_gui_GetNextDlgTabItem(window,focused,0);
            if((next==anchor || !anchor) && WORD(GUI_WINDOW_ADDR(window,menu)))native_gui_SendMessage(window,DEFAULT_MSG_SYSKEYUP,0,0);
            if(next!=focused)native_gui_SetFocus(next);
            return 0;
        }
        unsigned focused=WORD(GUI_WINDOW_ADDR(window,keyboard_focus));
        if(focused)native_gui_SendMessage(focused,(int)message,wp,lp);
    }else if(message==DEFAULT_MSG_SYSKEYUP && HALF(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND)native_gui_backend_TrackMenuBar(window,0);
    return 0;
}
FN(native_gui_default_60_9f)
unsigned native_gui_default_60_9f(unsigned window,unsigned message,unsigned wp,unsigned lp)
{ (void)window;(void)message;(void)wp;(void)lp;return 0; }
FN(native_gui_default_d0_ef)
unsigned native_gui_default_d0_ef(unsigned window,unsigned message,unsigned wp,unsigned lp)
{ (void)window;(void)message;(void)wp;(void)lp;return 0; }
FN(native_gui_default_140_16f)
unsigned native_gui_default_140_16f(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    (void)wp;(void)lp;
    if(message==DEFAULT_MSG_IDLE) {
        if(window==native_gui_internal_MainWindow(native_gui_default_forwarded.window))
            native_gui_SendNotifyMessage(native_gui_default_forwarded.window,native_gui_default_forwarded.message,native_gui_default_forwarded.wparam,native_gui_default_forwarded.lparam);
    }else if(message==DEFAULT_MSG_CARETBLINK) {
        native_gui_SetInstantPaint(1);native_gui_BlinkCaret((int)window);native_gui_SetInstantPaint(0);
    }
    return 0;
}

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_menu_tracking_pool")))
__typeof__(native_gui_menu_tracking_pool) native_gui_menu_tracking_pool;
_Static_assert(sizeof(native_gui_menu_tracking_pool)==16,"native_gui_menu_tracking_pool RAM extent");
