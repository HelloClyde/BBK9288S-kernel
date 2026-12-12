/* SPDX-License-Identifier: Apache-2.0
 * Isolated migration draft: default window core and menu tracking policy.
 * All policy is C. No instruction boundary assembly is required.
 */
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
#define HALF(a) (*(volatile short*)(a))
extern volatile unsigned native_gui_default_forwarded[];
extern unsigned native_runtime_memcpy(unsigned,unsigned,unsigned);
extern int native_gui_SendNotifyMessage(int,int,unsigned,unsigned);
extern unsigned native_gui_internal_MainWindow(unsigned);
extern unsigned native_gui_GetFocusChild(unsigned);
extern unsigned native_gui_GetNextDlgTabItem(unsigned,unsigned,unsigned);
extern unsigned native_gui_SetFocus(unsigned);
extern unsigned native_gui_block_alloc(unsigned);
extern unsigned char native_gui_menu_tracking_pool[];
#include "native_gui_menu_lifecycle.h"
static inline unsigned native_gui_backend_GetMenu(unsigned w)
{return(unsigned)native_gui_GetMenu((int)w);}
static inline unsigned native_gui_backend_GetMenuItem(unsigned m,int index)
{return(unsigned)native_gui_GetSubMenu((int)m,index);}
static inline void native_gui_backend_GetMenuItemRect(unsigned w,int at,int *rect)
{
    T_GUI_Rect actual;
    if(native_gui_GetMenuBarItemRect((int)w,at,&actual)){
        rect[0]=actual.left;rect[1]=actual.top;rect[2]=actual.right;rect[3]=actual.bottom;
    }
}
/* Native target2030C26 is SDK WindowToScreen; its ignored result is void. */
extern void native_gui_backend_ClientToScreen(int,int*,int*);
extern int native_gui_backend_GetMetric(int);
static inline unsigned native_gui_backend_SetMenuItemState(unsigned w,int at,unsigned flags)
{return native_gui_HiliteMenuBarItem((int)w,at,flags);}
extern unsigned native_gui_backend_WindowChanged(int);

FN(native_gui_after_cleanup)
void native_gui_after_cleanup(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    native_gui_default_forwarded[0]=window;native_gui_default_forwarded[1]=message;
    native_gui_default_forwarded[2]=wp;native_gui_default_forwarded[3]=lp;
}
FN(native_gui_update_client_state)
unsigned native_gui_update_client_state(unsigned window)
{
    unsigned rectangles[8];
    native_runtime_memcpy((unsigned)rectangles,window+4,16);
    native_runtime_memcpy((unsigned)(rectangles+4),window+20,16);
    if((unsigned)native_gui_SendMessage(window,0x26,(unsigned)rectangles,(unsigned)(rectangles+4)))
        return native_runtime_memcpy(window+20,(unsigned)(rectangles+4),16);
    return 0;
}
FN(native_gui_backend_TrackPopupMenu)
unsigned native_gui_backend_TrackPopupMenu(unsigned menu,unsigned flags,int x,int y,unsigned owner)
{
    native_gui_SendMessage(0,0xfc,0,1);
    unsigned context=native_gui_block_alloc((unsigned)native_gui_menu_tracking_pool);
    WORD(context)=(unsigned)x;WORD(context+4)=(unsigned)y;WORD(context+16)=menu;
    WORD(context+20)=0;WORD(context+24)=~0u;WORD(context+28)=0;
    WORD(context+32)=owner;WORD(context+36)=flags;WORD(context+48)=0;WORD(context+44)=0;
    if(HALF(menu)==2)return (unsigned)native_gui_SendMessage(0,0xfb,0,context);
    return (unsigned)-3;
}
FN(native_gui_backend_TrackMenuBar)
unsigned native_gui_backend_TrackMenuBar(unsigned window,int index)
{
    unsigned menu=native_gui_backend_GetMenu(window);
    if(!menu)return (unsigned)-3;
    unsigned item=native_gui_backend_GetMenuItem(menu,index);
    if(!item)return (unsigned)-3;
    native_gui_SendMessage(0,0xfc,0,1);
    unsigned context=native_gui_block_alloc((unsigned)native_gui_menu_tracking_pool);
    int rect[4];
    native_gui_backend_GetMenuItemRect(window,index,rect);
    native_gui_backend_ClientToScreen(window,rect,rect+3);
    unsigned x=(unsigned)rect[0]-(unsigned)(native_gui_backend_GetMetric(14)>>1);
    WORD(context)=x;WORD(context+4)=(unsigned)rect[3];WORD(context+16)=item;
    WORD(context+20)=menu;WORD(context+24)=(unsigned)index;WORD(context+28)=0;
    WORD(context+32)=window;WORD(context+36)=0;WORD(context+48)=0;WORD(context+44)=0;
    native_gui_backend_SetMenuItemState(window,index,0);
    native_gui_SetInstantPaint(1);native_gui_backend_SetMenuItemState(window,index,2);native_gui_SetInstantPaint(0);
    native_gui_SendMessage(window,0x40,(unsigned)index,item);
    return (unsigned)native_gui_SendMessage(0,0xfb,0,context);
}
FN(native_gui_default_10_1f)
unsigned native_gui_default_10_1f(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    if((message==0x10 || message==0x11 || message==0x12) && window) {
        if(message==0x10 && wp==0x0f) {
            unsigned anchor=0,child=WORD(window+192);
            if(!child) {
                if(WORD(window+48))native_gui_SendMessage(window,0x15,0,0);
                return 0;
            }
            while(WORD(child+208)) {
                if((WORD(child+36)&0x0c010000u)==0x08010000u) {anchor=child;break;}
                child=WORD(child+208);
            }
            unsigned focused=native_gui_GetFocusChild(window);
            if(focused && ((unsigned)native_gui_SendMessage(focused,0x122,0,0)&2))return 0;
            unsigned next=native_gui_GetNextDlgTabItem(window,focused,0);
            if((next==anchor || !anchor) && WORD(window+48))native_gui_SendMessage(window,0x15,0,0);
            if(next!=focused)native_gui_SetFocus(next);
            return 0;
        }
        unsigned focused=WORD(window+196);
        if(focused)native_gui_SendMessage(focused,(int)message,wp,lp);
    }else if(message==0x15 && HALF(window+2)==0x11)native_gui_backend_TrackMenuBar(window,0);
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
    if(message==0x142) {
        if(window==native_gui_internal_MainWindow(native_gui_default_forwarded[0]))
            native_gui_SendNotifyMessage(native_gui_default_forwarded[0],native_gui_default_forwarded[1],native_gui_default_forwarded[2],native_gui_default_forwarded[3]);
    }else if(message==0x145) {
        native_gui_SetInstantPaint(1);native_gui_backend_WindowChanged((int)window);native_gui_SetInstantPaint(0);
    }
    return 0;
}
