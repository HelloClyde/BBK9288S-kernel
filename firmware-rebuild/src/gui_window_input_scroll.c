/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_text_calls.h"
#include "native_menu_bar_fields.h"
#include "native_window_fields.h"
#include "native_window_input.h"
#include "native_ial_record.h"
#include "native_gui_core_resources.h"
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define W(a) (*(volatile unsigned*)(a))
#define B(a) (*(volatile unsigned char*)(a))
#define H(a) (*(volatile unsigned short*)(a))
#define S(a) ((int)(a))
/* Two capture slots, two pairs of scrollbar hit codes and three
 * non-client press fields. The four scroll slots start at SCROLL_PART_NONE. */
enum {
    POINTER_CAPTURE_HOST=0, POINTER_CAPTURE_CHILD=1,
    POINTER_HORIZONTAL=2, POINTER_VERTICAL=4,
    POINTER_PRESSED_WINDOW=6, POINTER_PRESSED_PART=7, POINTER_CURRENT_PART=8
};
__attribute__((used,aligned(4),section(".bss.native_gui_default_input_state")))
volatile unsigned native_gui_default_input_state[9];
_Static_assert(sizeof(native_gui_default_input_state)==36,"window tracking state");
/* The drag records are horizontal first. Preserve the distinct position
 * commit timing of the two axes in message 11. */
enum { DRAG_ACTION, DRAG_THUMB_START, DRAG_POSITION, DRAG_POINTER_START, DRAG_WORDS };
enum { SCROLL_PRESSED, SCROLL_HOVER };
extern volatile unsigned native_gui_scroll_drag_state[2*DRAG_WORDS];
extern unsigned native_gui_geometry_ChildAt(unsigned,int,int,unsigned);
extern unsigned native_gui_geometry_CaptionPartGeometry(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_geometry_HScrollRect(unsigned,unsigned);
extern unsigned native_gui_geometry_VScrollRect(unsigned,unsigned);
extern unsigned native_gui_geometry_HScrollHit(unsigned,int,int);
extern unsigned native_gui_geometry_VScrollHit(unsigned,int,int);
extern int native_gui_PostMessage(int,int,unsigned,unsigned);
#include "native_gui_hook_calls.h"
extern void native_gui_after_cleanup(unsigned,unsigned,unsigned,unsigned);
#include "native_gui_window_calls.h"
#include "native_gui_window_drawing.h"
#include "native_gui_frames.h"
#include "native_gui_image_area.h"
#include "native_gui_menu_lifecycle.h"
extern unsigned native_gui_backend_TrackMenuBar(unsigned,int);
extern unsigned native_gui_backend_TrackPopupMenu(unsigned,unsigned,int,int,unsigned);
#include "native_runtime_integer.h"
static unsigned post_zero(unsigned a,int b,unsigned c,unsigned d){native_gui_PostMessage(a,b,c,d);return 0;}
static unsigned packed(unsigned x,unsigned y){return(x&65535)|(y<<16);}
FN(native_gui_input_transition)
unsigned native_gui_input_transition(unsigned window,unsigned message,unsigned wp,unsigned x,unsigned y)
{
    unsigned hit=0,capturehit=0,localx=0,localy=0,child=0;
    if(message==WIN_MSG_WINDOWCHANGED){
        if(native_gui_default_input_state[POINTER_CAPTURE_CHILD])native_gui_ReleaseCapture();
        native_gui_default_input_state[POINTER_CAPTURE_CHILD]=0;
        /* Refresh both axes even though capture cancellation ignores
         * their return values. They are int(void) getters in the SDK. */
        (void)native_gui_input_driver_pointer->GetMouseX();
        (void)native_gui_input_driver_pointer->GetMouseY();return 0;
    }
    unsigned capture=native_gui_default_input_state[POINTER_CAPTURE_CHILD];
    if(capture){
        unsigned host=native_gui_default_input_state[POINTER_CAPTURE_HOST];x-=W(GUI_WINDOW_ADDR(host,client.left));y-=W(GUI_WINDOW_ADDR(host,client.top));
        capturehit=(unsigned)native_gui_SendMessage(capture,WIN_MSG_NCHITTEST,x,y);
    }else{
        child=native_gui_geometry_ChildAt(window,(int)x,(int)y,(unsigned)&hit);
        if(child){localx=x-W(GUI_WINDOW_ADDR(child,client.left));localy=y-W(GUI_WINDOW_ADDR(child,client.top));}
    }
    switch(message){
    case WIN_MSG_MOUSEMOVE:
        capture=native_gui_default_input_state[POINTER_CAPTURE_CHILD];
        if(capture)return post_zero(capture,WIN_MSG_NCMOUSEMOVE,capturehit,packed(x,y));
        {unsigned old=W(GUI_WINDOW_ADDR(window,hover));
        if(old!=child){
            if(old){native_gui_PostMessage(old,WIN_MSG_MOUSEMOVEIN,0,child);old=W(GUI_WINDOW_ADDR(window,hover));native_gui_PostMessage(old,WIN_MSG_NCMOUSEMOVE,WIN_HT_OUT,packed(x,y));}
            if(child)native_gui_PostMessage(child,WIN_MSG_MOUSEMOVEIN,1,W(GUI_WINDOW_ADDR(window,hover)));
            W(GUI_WINDOW_ADDR(window,hover))=child;
        }}
        if(!child){W(GUI_WINDOW_ADDR(window,hover))=0;return 0;}
        if(W(GUI_WINDOW_ADDR(child,style))&WIN_WS_DISABLED)return 0;
        if(hit==WIN_HT_CLIENT){native_gui_PostMessage(child,WIN_MSG_NCMOUSEMOVE,WIN_HT_CLIENT,packed(x,y));return post_zero(child,WIN_MSG_MOUSEMOVE,wp,packed(localx,localy));}
        return post_zero(child,WIN_MSG_NCMOUSEMOVE,hit,packed(x,y));
    case WIN_MSG_LBUTTONDOWN:case WIN_MSG_RBUTTONDOWN:
        if(!child)break;
        {unsigned disabled=W(GUI_WINDOW_ADDR(child,style))&WIN_WS_DISABLED;if(disabled)return 0;
        native_gui_PostMessage(child,WIN_MSG_MOUSEACTIVE,hit,disabled);}
        if(hit==WIN_HT_CLIENT){
            native_gui_PostMessage(child,(int)message,wp,packed(localx,localy));
            if(native_gui_default_input_state[POINTER_CAPTURE_CHILD])native_gui_ReleaseCapture();
            native_gui_default_input_state[POINTER_CAPTURE_CHILD]=0;return 0;
        }
        if(hit&WIN_HT_NEEDCAPTURE){native_gui_SetCapture(child);native_gui_default_input_state[POINTER_CAPTURE_HOST]=window;native_gui_default_input_state[POINTER_CAPTURE_CHILD]=child;}
        else{if(native_gui_default_input_state[POINTER_CAPTURE_CHILD])native_gui_ReleaseCapture();native_gui_default_input_state[POINTER_CAPTURE_CHILD]=0;}
        return post_zero(child,(int)message+WIN_MSG_NCMOUSEOFF,hit,packed(x,y));
    case WIN_MSG_LBUTTONUP:case WIN_MSG_RBUTTONUP:
        capture=native_gui_default_input_state[POINTER_CAPTURE_CHILD];
        if(capture){
            native_gui_PostMessage(capture,(int)message+WIN_MSG_NCMOUSEOFF,capturehit,packed(x,y));native_gui_ReleaseCapture();
            native_gui_default_input_state[POINTER_CAPTURE_HOST]=0;native_gui_default_input_state[POINTER_CAPTURE_CHILD]=0;return 0;
        }
        if(!child)break;
        if(W(GUI_WINDOW_ADDR(child,style))&WIN_WS_DISABLED)return 0;
        if(hit==WIN_HT_CLIENT)return post_zero(child,(int)message,wp,packed(localx,localy));
        return post_zero(child,(int)message+WIN_MSG_NCMOUSEOFF,hit,packed(x,y));
    case WIN_MSG_LBUTTONDBLCLK:case WIN_MSG_RBUTTONDBLCLK:
        if(!child)break;
        if(W(GUI_WINDOW_ADDR(child,style))&WIN_WS_DISABLED)return 0;
        if(hit==WIN_HT_CLIENT)return post_zero(child,(int)message,wp,packed(localx,localy));
        return post_zero(child,(int)message+WIN_MSG_NCMOUSEOFF,hit,packed(x,y));
    default:return 0;
    }
    unsigned focus=W(GUI_WINDOW_ADDR(window,keyboard_focus));
    return focus?post_zero(focus,(int)message+WIN_MSG_NCMOUSEOFF,WIN_HT_OUT,packed(x,y)):0;
}
FN(native_gui_input_PressPart)
unsigned native_gui_input_PressPart(unsigned window,unsigned hit)
{
    unsigned x,y,width,height;
    if(!native_gui_geometry_CaptionPartGeometry(window,hit,(unsigned)&x,(unsigned)&y,(unsigned)&width,(unsigned)&height))return 0;
    native_gui_SetInstantPaint(1);unsigned dc=(unsigned)native_gui_GetDC(window);
    width=width-1+x;height=height-1+y;
    unsigned color=native_gui_GetWindowElementColor(0x23);native_gui_SetPenColor(dc,color);
    native_gui_Rectangle(dc,x,y,width,height);
    color=native_gui_GetWindowElementColor(0x21);native_gui_SetPenColor(dc,color);
    native_gui_Rectangle(dc,x+1,y+1,width-1,height-1);
    native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);native_gui_SetInstantPaint(0);return 1;
}
FN(native_gui_input_RestorePart)
unsigned native_gui_input_RestorePart(unsigned window,unsigned hit)
{
    unsigned x,y,width,height,bitmap=0;
    if(!native_gui_geometry_CaptionPartGeometry(window,hit,(unsigned)&x,(unsigned)&y,(unsigned)&width,(unsigned)&height))return 0;
    native_gui_SetInstantPaint(1);unsigned dc=(unsigned)native_gui_GetDC(window);
    switch(hit){case WIN_HT_MAXBUTTON:bitmap=GUI_CONTROL_IMAGE(maximize);break;case WIN_HT_MINBUTTON:bitmap=GUI_CONTROL_IMAGE(minimize);break;case WIN_HT_CLOSEBUTTON:bitmap=GUI_CONTROL_IMAGE(close);break;case SCROLL_PART_UP:bitmap=GUI_CONTROL_IMAGE(up);break;case SCROLL_PART_DOWN:bitmap=GUI_CONTROL_IMAGE(down);break;case SCROLL_PART_LEFT:bitmap=GUI_CONTROL_IMAGE(left);break;case SCROLL_PART_RIGHT:bitmap=GUI_CONTROL_IMAGE(right);break;}
    if(bitmap)native_gui_PutImageArea((int)dc,(int)x,(int)y,(int)width,(int)height,(unsigned char*)bitmap);
    native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);native_gui_SetInstantPaint(0);return 1;
}
FN(native_gui_input_MenuHover)
void native_gui_input_MenuHover(unsigned window,unsigned message,unsigned wp,unsigned x,unsigned y)
{
    unsigned menu=W(GUI_WINDOW_ADDR(window,menu));if(!menu)return;
    int old=(int)W(menu+MENU_BAR_OFFSET(hover_index));
    if(wp==1){if(old>=0)native_gui_HiliteMenuBarItem((int)window,old,0);return;}
    int next=native_gui_menu_BarHit(window,(int)x,(int)y);if(next==old)return;
    if(old>=0)native_gui_HiliteMenuBarItem((int)window,old,0);
    if(next>=0){W(menu+MENU_BAR_OFFSET(hover_index))=(unsigned)next;W(menu+MENU_BAR_OFFSET(hover_state))=1;}
    else W(menu+MENU_BAR_OFFSET(hover_index))=~0u;
}
static unsigned scroll_input(unsigned window,unsigned message,unsigned x,unsigned y,unsigned horizontal)
{
    unsigned r[4];
    if(horizontal)native_gui_geometry_HScrollRect(window,(unsigned)r);else native_gui_geometry_VScrollRect(window,(unsigned)r);
    unsigned arrow=horizontal?27:26;
    r[horizontal?0:1]+=(unsigned)native_gui_messagebox_GetMainWinMetrics((int)arrow);
    r[horizontal?2:3]-=(unsigned)native_gui_messagebox_GetMainWinMetrics((int)arrow);
    unsigned hit=horizontal?native_gui_geometry_HScrollHit(window,(int)x,(int)y):native_gui_geometry_VScrollHit(window,(int)x,(int)y);
    unsigned scroll=window+(horizontal?offsetof(struct NativeWindowFields,horizontal):
                                       offsetof(struct NativeWindowFields,vertical));
    unsigned coord=horizontal?x:y;
    volatile unsigned *drag=native_gui_scroll_drag_state+(horizontal?0:DRAG_WORDS);
    volatile unsigned *active=native_gui_default_input_state+(horizontal?POINTER_HORIZONTAL:POINTER_VERTICAL);
    if(B(GUI_SCROLL_ADDR(scroll,flags))&3)active[SCROLL_PRESSED]=SCROLL_PART_NONE;
    if(hit==SCROLL_PART_NONE&&active[SCROLL_PRESSED]==SCROLL_PART_NONE)return 0;
    unsigned msg=horizontal?WIN_MSG_HSCROLL:WIN_MSG_VSCROLL;
    if(message==WIN_MSG_NCLBUTTONDOWN){
        drag[DRAG_THUMB_START]=W(GUI_SCROLL_ADDR(scroll,thumb_position));
        drag[DRAG_POSITION]=W(GUI_SCROLL_ADDR(scroll,position));
        drag[DRAG_POINTER_START]=coord;
        active[SCROLL_PRESSED]=hit;active[SCROLL_HOVER]=hit;
        unsigned first=horizontal?SCROLL_PART_LEFT:SCROLL_PART_UP;
        if(hit==first){native_gui_input_PressPart(window,hit);if(W(GUI_SCROLL_ADDR(scroll,position))==W(GUI_SCROLL_ADDR(scroll,minimum)))return 1;drag[DRAG_ACTION]=horizontal?WIN_SB_LINELEFT:WIN_SB_LINEUP;}
        else if(hit==first+1){native_gui_input_PressPart(window,hit);if(W(GUI_SCROLL_ADDR(scroll,position))==W(GUI_SCROLL_ADDR(scroll,maximum)))return 1;drag[DRAG_ACTION]=horizontal?WIN_SB_LINERIGHT:WIN_SB_LINEDOWN;}
        else if(hit==first+2){if(W(GUI_SCROLL_ADDR(scroll,position))==W(GUI_SCROLL_ADDR(scroll,minimum)))return 1;drag[DRAG_ACTION]=horizontal?WIN_SB_PAGELEFT:WIN_SB_PAGEUP;}
        else if(hit==first+3){if(W(GUI_SCROLL_ADDR(scroll,position))==W(GUI_SCROLL_ADDR(scroll,maximum)))return 1;drag[DRAG_ACTION]=horizontal?WIN_SB_PAGERIGHT:WIN_SB_PAGEDOWN;}
        else if(hit==SCROLL_PART_THUMB){drag[DRAG_ACTION]=WIN_SB_THUMBTRACK;return 1;}
        native_gui_SendNotifyMessage(window,(unsigned)msg,drag[DRAG_ACTION],0);
        native_gui_after_cleanup(window,message,0,packed(x,y));return 1;
    }
    if(message==WIN_MSG_NCLBUTTONUP){
        if(drag[DRAG_ACTION]==WIN_SB_THUMBTRACK&&active[SCROLL_PRESSED]==SCROLL_PART_THUMB){
            unsigned lo=W(GUI_SCROLL_ADDR(scroll,minimum)),hi=W(GUI_SCROLL_ADDR(scroll,maximum));
            unsigned candidate=native_runtime_map_divide(
                (coord+drag[DRAG_THUMB_START]-drag[DRAG_POINTER_START])*(hi-lo),
                r[horizontal?2:3]-r[horizontal?0:1])+lo;
            if(candidate!=drag[DRAG_POSITION]&&S(candidate)>=S(lo)&&S(candidate)<=S(hi))native_gui_SendNotifyMessage(window,(unsigned)msg,WIN_SB_THUMBPOSITION,candidate);
            active[SCROLL_PRESSED]=SCROLL_PART_NONE;active[SCROLL_HOVER]=SCROLL_PART_NONE;native_gui_after_cleanup(0,0,0,0);return 1;
        }
        if(active[SCROLL_PRESSED]!=SCROLL_PART_NONE){native_gui_input_RestorePart(window,hit);native_gui_SendNotifyMessage(window,(unsigned)msg,WIN_SB_ENDSCROLL,0);native_gui_after_cleanup(0,0,0,0);}
        active[SCROLL_PRESSED]=SCROLL_PART_NONE;active[SCROLL_HOVER]=SCROLL_PART_NONE;return 1;
    }
    if(message==WIN_MSG_NCMOUSEMOVE){
        unsigned action=drag[DRAG_ACTION];
        if(action==WIN_SB_THUMBTRACK&&active[SCROLL_PRESSED]==SCROLL_PART_THUMB){
            unsigned lo=W(GUI_SCROLL_ADDR(scroll,minimum)),hi=W(GUI_SCROLL_ADDR(scroll,maximum));
            unsigned candidate=native_runtime_map_divide(
                (coord+drag[DRAG_THUMB_START]-drag[DRAG_POINTER_START])*(hi-lo),
                r[horizontal?2:3]-r[horizontal?0:1])+lo;
            if(candidate!=drag[DRAG_POSITION]&&S(candidate)>=S(lo)&&S(candidate)<=S(hi)){
                native_gui_SendNotifyMessage(window,(unsigned)msg,action,candidate);
                if(horizontal){native_gui_after_cleanup(0,0,0,0);drag[DRAG_POSITION]=candidate;}
            }
            if(!horizontal){drag[DRAG_POSITION]=candidate;native_gui_after_cleanup(0,0,0,0);}
        }else{
            unsigned hover=active[SCROLL_HOVER],pressed=active[SCROLL_PRESSED];
            if(hover==pressed){if(hit!=hover)native_gui_input_RestorePart(window,hover);}
            else if(hit==pressed)native_gui_input_PressPart(window,hit);
        }
        active[SCROLL_HOVER]=hit;return 1;
    }
    return 1;
}
FN(native_gui_input_HScroll)
unsigned native_gui_input_HScroll(unsigned window,unsigned message,unsigned x,unsigned y){return scroll_input(window,message,x,y,1);}
FN(native_gui_input_VScroll)
unsigned native_gui_input_VScroll(unsigned window,unsigned message,unsigned x,unsigned y){return scroll_input(window,message,x,y,0);}
FN(native_gui_default_08_0f)
unsigned native_gui_default_08_0f(unsigned window,unsigned message,unsigned hit,unsigned x,unsigned y)
{
    if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND&&message==WIN_MSG_NCMOUSEMOVE)native_gui_input_MenuHover(window,message,hit,x,y);
    if((W(GUI_WINDOW_ADDR(window,style))&WIN_WS_HSCROLL)&&native_gui_input_HScroll(window,message,x,y))return 0;
    if((W(GUI_WINDOW_ADDR(window,style))&WIN_WS_VSCROLL)&&native_gui_input_VScroll(window,message,x,y))return 0;
    switch(message){
    case WIN_MSG_NCLBUTTONDOWN:
        if(hit==WIN_HT_MENUBAR){int index=native_gui_menu_BarHit(window,(int)x,(int)y);if(index>=0)native_gui_backend_TrackMenuBar(window,index);return 0;}
        native_gui_default_input_state[POINTER_PRESSED_PART]=hit;native_gui_default_input_state[POINTER_CURRENT_PART]=hit;native_gui_default_input_state[POINTER_PRESSED_WINDOW]=window;native_gui_input_PressPart(window,hit);return 0;
    case WIN_MSG_NCMOUSEMOVE:{
        unsigned hover=W(GUI_WINDOW_ADDR(window,hover));
        if(hover&&hit==WIN_HT_OUT){native_gui_PostMessage(hover,WIN_MSG_MOUSEMOVEIN,0,0);native_gui_PostMessage(W(GUI_WINDOW_ADDR(window,hover)),WIN_MSG_NCMOUSEMOVE,hit,packed(x,y));W(GUI_WINDOW_ADDR(window,hover))=0;}
        unsigned pressed=native_gui_default_input_state[POINTER_PRESSED_PART];
        if(!pressed||(pressed==WIN_HT_CAPTION&&native_gui_default_input_state[POINTER_PRESSED_WINDOW]==window))return 0;
        unsigned old=native_gui_default_input_state[POINTER_CURRENT_PART];
        if(old==pressed){if(hit!=old){native_gui_input_RestorePart(window,old);native_gui_default_input_state[POINTER_CURRENT_PART]=hit;}}
        else if(hit==native_gui_default_input_state[POINTER_PRESSED_PART]){native_gui_input_PressPart(window,hit);native_gui_default_input_state[POINTER_CURRENT_PART]=hit;}
        return 0;}
    case WIN_MSG_NCLBUTTONUP:{
        unsigned pressed=native_gui_default_input_state[POINTER_PRESSED_PART];
        if(pressed!=WIN_HT_CAPTION&&hit==pressed){
            native_gui_input_RestorePart(window,hit);
            if(hit==WIN_HT_CLOSEBUTTON)native_gui_SendNotifyMessage(window,WIN_MSG_CLOSE,0,0);
            else if(hit==WIN_HT_MAXBUTTON)native_gui_SendNotifyMessage(window,WIN_MSG_MAXIMIZE,0,0);
            else if(hit==WIN_HT_MINBUTTON)native_gui_SendNotifyMessage(window,WIN_MSG_MINIMIZE,0,0);
            else if(hit==WIN_HT_ICON&&W(GUI_WINDOW_ADDR(window,system_menu)))native_gui_backend_TrackPopupMenu(W(GUI_WINDOW_ADDR(window,system_menu)),0x2000,(int)x,(int)y,window);
        }
        native_gui_default_input_state[POINTER_PRESSED_PART]=0;native_gui_default_input_state[POINTER_CURRENT_PART]=0;native_gui_default_input_state[POINTER_PRESSED_WINDOW]=0;return 0;}
    case WIN_MSG_NCRBUTTONUP:if(hit==WIN_HT_CAPTION&&W(GUI_WINDOW_ADDR(window,system_menu)))native_gui_backend_TrackPopupMenu(W(GUI_WINDOW_ADDR(window,system_menu)),0x2000,(int)x,(int)y,window);return 0;
    case WIN_MSG_NCLBUTTONDBLCLK:if(hit==WIN_HT_ICON)native_gui_SendNotifyMessage(window,WIN_MSG_CLOSE,0,0);return 0;
    default:return 0;
    }
}

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_scroll_drag_state")))
volatile unsigned native_gui_scroll_drag_state[2*DRAG_WORDS];
_Static_assert(sizeof(native_gui_scroll_drag_state)==32,"native_gui_scroll_drag_state RAM extent");
