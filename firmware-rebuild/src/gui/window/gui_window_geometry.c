/* SPDX-License-Identifier: Apache-2.0
 * Isolated C draft, original 9288S geometry / hit-test family.
 */
#include "native_gui_control_messages.h"
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "native_window_input.h"
#include "native_subsystems.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define W(a) (*(volatile unsigned*)(a))
#define B(a) (*(volatile unsigned char*)(a))
#define H(a) (*(volatile unsigned short*)(a))
#define S(x) ((int)(x))
#include "native_runtime_bytes.h"
#include "native_gui_window_calls.h"
#include "native_gui_hit_test.h"
#include "native_runtime_soft.h"

FN(native_gui_geometry_ChildAt)
unsigned native_gui_geometry_ChildAt(unsigned window,int x,int y,unsigned output)
{
    unsigned c=W(GUI_WINDOW_ADDR(window,focused_child)),hit;
    if(c) {
        if(W(GUI_WINDOW_ADDR(c,focused_child))){if(output)W(output)=12;return c;}
        hit=(unsigned)native_gui_SendMessage(c,BBK_MSG_NCHITTEST,(unsigned)x,(unsigned)y);
        if(hit!=1&&hit!=3){if(output)W(output)=hit;return c;}
    }
    for(c=W(GUI_WINDOW_ADDR(window,first_child));c;c=W(GUI_WINDOW_ADDR(c,link.control.next))) {
        if((W(GUI_WINDOW_ADDR(c,style))&BBK_WS_VISIBLE)&&native_gui_PtInRect((const volatile native_gui_rectangle *)(GUI_WINDOW_ADDR(c,outer.left)),x,y)) {
            hit=(unsigned)native_gui_SendMessage(c,BBK_MSG_NCHITTEST,(unsigned)x,(unsigned)y);
            if(hit!=1&&hit!=3){if(output)W(output)=hit;return c;}
        }
    }
    return 0;
}
FN(native_gui_geometry_Border)
unsigned native_gui_geometry_Border(unsigned window)
{
    if(W(GUI_WINDOW_ADDR(window,style))&BBK_WS_BORDER)return (unsigned)native_gui_messagebox_GetMainWinMetrics(2);
    if(W(GUI_WINDOW_ADDR(window,style))&BBK_WS_THICKFRAME)return (unsigned)native_gui_messagebox_GetMainWinMetrics(3);
    if(W(GUI_WINDOW_ADDR(window,style))&BBK_WS_THINFRAME)return (unsigned)native_gui_messagebox_GetMainWinMetrics(4);
    return 0;
}
FN(native_gui_geometry_VScrollRect)
unsigned native_gui_geometry_VScrollRect(unsigned window,unsigned out)
{
    if(!(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_VSCROLL))return 0;
    unsigned border=native_gui_geometry_Border(window),m=(unsigned)native_gui_messagebox_GetMainWinMetrics(25);
    W(GUI_RECT_ADDR(out,left))=W(GUI_WINDOW_ADDR(window,outer.right))-m-border+1;W(GUI_RECT_ADDR(out,right))=W(GUI_WINDOW_ADDR(window,outer.right))-border;
    W(GUI_RECT_ADDR(out,top))=W(GUI_WINDOW_ADDR(window,client.top));W(GUI_RECT_ADDR(out,bottom))=W(GUI_WINDOW_ADDR(window,outer.bottom))-border;
    if((W(GUI_WINDOW_ADDR(window,style))&WIN_WS_HSCROLL)&&!(B(GUI_WINDOW_ADDR(window,horizontal.flags))&2))W(GUI_RECT_ADDR(out,bottom))-=(unsigned)native_gui_messagebox_GetMainWinMetrics(28);
    return 1;
}
FN(native_gui_geometry_HScrollRect)
unsigned native_gui_geometry_HScrollRect(unsigned window,unsigned out)
{
    if(!(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_HSCROLL))return 0;
    unsigned border=native_gui_geometry_Border(window),m=(unsigned)native_gui_messagebox_GetMainWinMetrics(28);
    W(GUI_RECT_ADDR(out,top))=W(GUI_WINDOW_ADDR(window,outer.bottom))-m-border+1;W(GUI_RECT_ADDR(out,bottom))=W(GUI_WINDOW_ADDR(window,outer.bottom))-border;
    W(GUI_RECT_ADDR(out,left))=W(GUI_WINDOW_ADDR(window,client.left));W(GUI_RECT_ADDR(out,right))=W(GUI_WINDOW_ADDR(window,outer.right))-border;
    if((W(GUI_WINDOW_ADDR(window,style))&WIN_WS_VSCROLL)&&!(B(GUI_WINDOW_ADDR(window,vertical.flags))&2))W(GUI_RECT_ADDR(out,right))-=(unsigned)native_gui_messagebox_GetMainWinMetrics(25);
    return 1;
}
FN(native_gui_geometry_HScrollHit)
unsigned native_gui_geometry_HScrollHit(unsigned window,int x,int y)
{
    unsigned r[4],part[4];
    if((B(GUI_WINDOW_ADDR(window,horizontal.flags))&3))return SCROLL_PART_NONE;
    if(!native_gui_geometry_HScrollRect(window,(unsigned)r))return SCROLL_PART_NONE;
    if(!native_gui_PtInRect((const volatile native_gui_rectangle *)(r),x,y))return SCROLL_PART_NONE;
    part[1]=r[1];part[3]=r[3];part[0]=r[0];part[2]=r[0]+(unsigned)native_gui_messagebox_GetMainWinMetrics(27);
    if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return SCROLL_PART_LEFT;
    part[0]=r[2]-(unsigned)native_gui_messagebox_GetMainWinMetrics(27);part[2]=r[2];
    if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return SCROLL_PART_RIGHT;
    unsigned p=r[0]+W(GUI_WINDOW_ADDR(window,horizontal.thumb_position))+(unsigned)native_gui_messagebox_GetMainWinMetrics(27);
    if(x<S(p))return SCROLL_PART_PAGE_LEFT;
    p=r[0]+W(GUI_WINDOW_ADDR(window,horizontal.thumb_position))+W(GUI_WINDOW_ADDR(window,horizontal.thumb_length))+(unsigned)native_gui_messagebox_GetMainWinMetrics(27);
    return x>S(p)?SCROLL_PART_PAGE_RIGHT:SCROLL_PART_THUMB;
}
FN(native_gui_geometry_VScrollHit)
unsigned native_gui_geometry_VScrollHit(unsigned window,int x,int y)
{
    unsigned r[4],part[4];
    if(B(GUI_WINDOW_ADDR(window,vertical.flags))&3)return SCROLL_PART_NONE;
    if(!native_gui_geometry_VScrollRect(window,(unsigned)r))return SCROLL_PART_NONE;
    if(!native_gui_PtInRect((const volatile native_gui_rectangle *)(r),x,y))return SCROLL_PART_NONE;
    part[0]=r[0];part[2]=r[2];part[1]=r[1];part[3]=r[1]+(unsigned)native_gui_messagebox_GetMainWinMetrics(26);
    if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return SCROLL_PART_UP;
    part[1]=r[3]-(unsigned)native_gui_messagebox_GetMainWinMetrics(26);part[3]=r[3];
    if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return SCROLL_PART_DOWN;
    unsigned p=r[1]+W(GUI_WINDOW_ADDR(window,vertical.thumb_position))+(unsigned)native_gui_messagebox_GetMainWinMetrics(26);
    if(y<S(p))return SCROLL_PART_PAGE_UP;
    p=r[1]+W(GUI_WINDOW_ADDR(window,vertical.thumb_position))+W(GUI_WINDOW_ADDR(window,vertical.thumb_length))+(unsigned)native_gui_messagebox_GetMainWinMetrics(26);
    return y>S(p)?SCROLL_PART_PAGE_DOWN:SCROLL_PART_THUMB;
}
FN(native_gui_geometry_ScrollPartGeometry)
unsigned native_gui_geometry_ScrollPartGeometry(unsigned window,int hit,unsigned x,unsigned y,unsigned width,unsigned height)
{
    unsigned r[4];
    /* An obsolete/nonexistent scrollbar hit has no rectangle. The factory
     * code ignored this failure and read uninitialized stack coordinates.
     * Reject it before writing outputs or requesting metrics. */
    if(hit<=SCROLL_PART_PAGE_RIGHT) {if(!native_gui_geometry_HScrollRect(window,(unsigned)r))return 0;}
    else if(!native_gui_geometry_VScrollRect(window,(unsigned)r))return 0;
    W(width)=(unsigned)native_gui_messagebox_GetMainWinMetrics(27);W(height)=(unsigned)native_gui_messagebox_GetMainWinMetrics(28);
    switch(hit){
    case SCROLL_PART_RIGHT:W(x)=r[2]-(unsigned)native_gui_messagebox_GetMainWinMetrics(27)+1;W(y)=r[1];break;
    case SCROLL_PART_LEFT:case SCROLL_PART_UP:W(x)=r[0];W(y)=r[1];break;
    case SCROLL_PART_DOWN:W(x)=r[0];W(y)=r[3]-(unsigned)native_gui_messagebox_GetMainWinMetrics(26)+1;break;
    default:return 0;
    }
    W(x)-=W(GUI_WINDOW_ADDR(window,outer.left));W(y)-=W(GUI_WINDOW_ADDR(window,outer.top));return 1;
}
FN(native_gui_geometry_CaptionPartGeometry)
unsigned native_gui_geometry_CaptionPartGeometry(unsigned window,unsigned hit,unsigned x,unsigned y,unsigned width,unsigned height)
{
    if(hit&SCROLL_PART_MASK)return native_gui_geometry_ScrollPartGeometry(window,(int)hit,x,y,width,height);
    unsigned border=native_gui_geometry_Border(window),icon=0;
    if(!(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_CAPTION))return 0;
    if(W(GUI_WINDOW_ADDR(window,icon))){native_gui_messagebox_GetMainWinMetrics(6);icon=(unsigned)native_gui_messagebox_GetMainWinMetrics(7);}
    unsigned caption=(unsigned)native_gui_messagebox_GetMainWinMetrics(5);
    unsigned right=W(GUI_WINDOW_ADDR(window,outer.right))-W(GUI_WINDOW_ADDR(window,outer.left))-border;
    W(x)=right-(unsigned)native_gui_messagebox_GetMainWinMetrics(23);
    W(y)=(unsigned)native_gui_messagebox_GetMainWinMetrics(22);
    W(width)=(unsigned)native_gui_messagebox_GetMainWinMetrics(23);
    unsigned sy=W(y);
    unsigned gap=caption-sy;
    if(S(sy)<S(caption)) {W(y)=border+(unsigned)(S(gap)>>1);W(height)=(unsigned)native_gui_messagebox_GetMainWinMetrics(22);}
    else {W(y)=border;W(height)=icon;}
    if(!(W(GUI_WINDOW_ADDR(window,extra_style))&WIN_WS_EX_NOCLOSEBOX)) {
        if(hit==WIN_HT_CLOSEBUTTON)return 1;
        W(x)-=(unsigned)native_gui_messagebox_GetMainWinMetrics(23);
        W(x)-=(unsigned)native_gui_messagebox_GetMainWinMetrics(24)*2;
    }
    if(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_MAXIMIZEBOX) {
        if(hit==WIN_HT_MAXBUTTON)return 1;
        W(x)-=(unsigned)native_gui_messagebox_GetMainWinMetrics(23);
        W(x)-=(unsigned)native_gui_messagebox_GetMainWinMetrics(24);
    }
    if(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_MINIMIZEBOX)return hit==WIN_HT_MINBUTTON;
    return 0;
}
static unsigned unsigned_float(unsigned n)
{
    if(S(n)>=0)return native_soft_int_to_float((int)n);
    unsigned f=native_soft_int_to_float((int)((n>>1)|(n&1)));
    return native_soft_float_add(f,f);
}
static unsigned rounded_ratio(unsigned product,unsigned divisor)
{
    unsigned f=unsigned_float(product);
    unsigned d=native_soft_int_to_float((int)divisor);
    unsigned q=native_soft_float_div(f,d);
    unsigned long long qd=native_soft_float_to_double(q);
    return (unsigned)native_soft_double_to_int(native_soft_double_add(qd,0x3fe0000000000000ULL));
}
FN(native_gui_geometry_UpdateThumb)
void native_gui_geometry_UpdateThumb(unsigned window,unsigned horizontal,unsigned rect)
{
    unsigned scroll=GUI_WINDOW_ADDR(window,vertical)+(horizontal?sizeof(native_scrollbar_state):0);
    if(W(GUI_SCROLL_ADDR(scroll,minimum))==W(GUI_SCROLL_ADDR(scroll,maximum))) {
        B(GUI_SCROLL_ADDR(scroll,flags))|=2;native_gui_SendMessage(window,BBK_MSG_CHANGESIZE,0,0);return;
    }
    unsigned arrow=(unsigned)native_gui_messagebox_GetMainWinMetrics(horizontal?27:26);
    unsigned span=(horizontal?W(GUI_RECT_ADDR(rect,right))-W(GUI_RECT_ADDR(rect,left)):W(GUI_RECT_ADDR(rect,bottom))-W(GUI_RECT_ADDR(rect,top)))-(arrow*2-1);
    if(!W(GUI_SCROLL_ADDR(scroll,page))) {
        W(GUI_SCROLL_ADDR(scroll,thumb_length))=(unsigned)native_gui_messagebox_GetMainWinMetrics(30);
        if(S(W(GUI_SCROLL_ADDR(scroll,thumb_length)))>S(span))W(GUI_SCROLL_ADDR(scroll,thumb_length))=(unsigned)native_gui_messagebox_GetMainWinMetrics(29);
    } else {
        W(GUI_SCROLL_ADDR(scroll,thumb_length))=rounded_ratio(span*W(GUI_SCROLL_ADDR(scroll,page)),W(GUI_SCROLL_ADDR(scroll,maximum))-W(GUI_SCROLL_ADDR(scroll,minimum)));
        unsigned minimum=(unsigned)native_gui_messagebox_GetMainWinMetrics(29)-3;
        if(S(W(GUI_SCROLL_ADDR(scroll,thumb_length)))<S(minimum))W(GUI_SCROLL_ADDR(scroll,thumb_length))=(unsigned)native_gui_messagebox_GetMainWinMetrics(29)-3;
    }
    W(GUI_SCROLL_ADDR(scroll,thumb_position))=rounded_ratio(span*(W(GUI_SCROLL_ADDR(scroll,position))-W(GUI_SCROLL_ADDR(scroll,minimum))),W(GUI_SCROLL_ADDR(scroll,maximum))-W(GUI_SCROLL_ADDR(scroll,minimum)));
    unsigned len=W(GUI_SCROLL_ADDR(scroll,thumb_length));
    if(S(W(GUI_SCROLL_ADDR(scroll,thumb_position))+len)>S(span))W(GUI_SCROLL_ADDR(scroll,thumb_position))=span-len;
    if(S(W(GUI_SCROLL_ADDR(scroll,thumb_position)))<0)W(GUI_SCROLL_ADDR(scroll,thumb_position))=0;
}
FN(native_gui_geometry_UpdateClient)
void native_gui_geometry_UpdateClient(unsigned window,unsigned proposed,unsigned output)
{
    unsigned border=native_gui_geometry_Border(window),caption=0,menu=0;
    if(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_CAPTION) {
        caption=(unsigned)native_gui_messagebox_GetMainWinMetrics(5);
        if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND&&W(GUI_WINDOW_ADDR(window,icon))){native_gui_messagebox_GetMainWinMetrics(6);native_gui_messagebox_GetMainWinMetrics(7);}
    }
    if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND&&W(GUI_WINDOW_ADDR(window,menu)))menu=(unsigned)native_gui_messagebox_GetMainWinMetrics(8)+(unsigned)native_gui_messagebox_GetMainWinMetrics(10)*2;
    if(proposed) {
        native_runtime_memcpy(GUI_WINDOW_ADDR(window,outer.left),proposed,16);
        unsigned minwidth=0,minheight=menu+caption*2;
        if(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_VSCROLL) {minwidth=(unsigned)native_gui_messagebox_GetMainWinMetrics(25);unsigned m=(unsigned)native_gui_messagebox_GetMainWinMetrics(26);minheight+=(m+(unsigned)native_gui_messagebox_GetMainWinMetrics(29))*2;}
        if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND)minwidth+=(unsigned)native_gui_messagebox_GetMainWinMetrics(0);
        if(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_HSCROLL) {minheight+=(unsigned)native_gui_messagebox_GetMainWinMetrics(28);unsigned m=(unsigned)native_gui_messagebox_GetMainWinMetrics(27);minwidth+=(m+(unsigned)native_gui_messagebox_GetMainWinMetrics(29))*2;}
        if(S(minheight)>S(W(GUI_WINDOW_ADDR(window,outer.bottom))-W(GUI_WINDOW_ADDR(window,outer.top))))W(GUI_WINDOW_ADDR(window,outer.bottom))=minheight+W(GUI_WINDOW_ADDR(window,outer.top));
        unsigned right=minwidth+W(GUI_WINDOW_ADDR(window,outer.left));
        if(S(W(GUI_WINDOW_ADDR(window,outer.right)))<S(right))W(GUI_WINDOW_ADDR(window,outer.right))=right;
        if(output)native_runtime_memcpy(output,GUI_WINDOW_ADDR(window,outer.left),16);
    }
    native_runtime_memcpy(GUI_WINDOW_ADDR(window,client.left),GUI_WINDOW_ADDR(window,outer.left),16);
    W(GUI_WINDOW_ADDR(window,client.left))+=border;unsigned top=W(GUI_WINDOW_ADDR(window,client.top))+border;
    W(GUI_WINDOW_ADDR(window,client.right))-=border;W(GUI_WINDOW_ADDR(window,client.bottom))-=border;
    W(GUI_WINDOW_ADDR(window,client.top))=top+caption+menu;
    unsigned r[4];
    if((W(GUI_WINDOW_ADDR(window,style))&WIN_WS_HSCROLL)&&!(B(GUI_WINDOW_ADDR(window,horizontal.flags))&2)) {
        native_gui_geometry_HScrollRect(window,(unsigned)r);native_gui_geometry_UpdateThumb(window,1,(unsigned)r);
        W(GUI_WINDOW_ADDR(window,client.bottom))-=(unsigned)native_gui_messagebox_GetMainWinMetrics(28);
    }
    if((W(GUI_WINDOW_ADDR(window,style))&WIN_WS_VSCROLL)&&!(B(GUI_WINDOW_ADDR(window,vertical.flags))&2)) {
        native_gui_geometry_VScrollRect(window,(unsigned)r);native_gui_geometry_UpdateThumb(window,0,(unsigned)r);
        W(GUI_WINDOW_ADDR(window,client.right))-=(unsigned)native_gui_messagebox_GetMainWinMetrics(25);
    }
}
FN(native_gui_geometry_CopyOuter)
unsigned native_gui_geometry_CopyOuter(unsigned window,unsigned output){return native_runtime_memcpy(output,GUI_WINDOW_ADDR(window,outer.left),16);}
FN(native_gui_geometry_CopyClient)
unsigned native_gui_geometry_CopyClient(unsigned window,unsigned output){return native_runtime_memcpy(output,GUI_WINDOW_ADDR(window,client.left),16);}
static unsigned style_border(unsigned style)
{
    if(style&BBK_WS_BORDER)return(unsigned)native_gui_messagebox_GetMainWinMetrics(2);
    if(style&BBK_WS_THICKFRAME)return(unsigned)native_gui_messagebox_GetMainWinMetrics(3);
    if(style&BBK_WS_THINFRAME)return(unsigned)native_gui_messagebox_GetMainWinMetrics(4);
    return 0;
}
FN(native_gui_geometry_OuterWidth)
unsigned native_gui_geometry_OuterWidth(unsigned style,unsigned width)
{
    unsigned border=style_border(style),scroll=0;
    if(style&BBK_WS_VSCROLL)scroll=(unsigned)native_gui_messagebox_GetMainWinMetrics(25);
    return width+border*2+scroll;
}
FN(native_gui_geometry_OuterHeight)
unsigned native_gui_geometry_OuterHeight(unsigned style,unsigned height,unsigned hasmenu)
{
    unsigned border=style_border(style),scroll=0,caption=0,menu=0;
    if(style&BBK_WS_HSCROLL)scroll=(unsigned)native_gui_messagebox_GetMainWinMetrics(28);
    if(style&BBK_WS_CAPTION)caption=(unsigned)native_gui_messagebox_GetMainWinMetrics(5);
    if(hasmenu)menu=(unsigned)native_gui_messagebox_GetMainWinMetrics(8)+(unsigned)native_gui_messagebox_GetMainWinMetrics(10)*2;
    return height+border*2+caption+scroll+menu;
}
FN(native_gui_geometry_NonClientHit)
unsigned native_gui_geometry_NonClientHit(unsigned window,int x,int y)
{
    unsigned border=native_gui_geometry_Border(window),r[4],cap[4],part[4];
    if((W(GUI_WINDOW_ADDR(window,style))&WIN_WS_HSCROLL)&&!(B(GUI_WINDOW_ADDR(window,horizontal.flags))&2)) {native_gui_geometry_HScrollRect(window,(unsigned)r);if(native_gui_PtInRect((const volatile native_gui_rectangle *)(r),x,y))return WIN_HT_HSCROLL;}
    if((W(GUI_WINDOW_ADDR(window,style))&WIN_WS_VSCROLL)&&!(B(GUI_WINDOW_ADDR(window,vertical.flags))&2)) {native_gui_geometry_VScrollRect(window,(unsigned)r);if(native_gui_PtInRect((const volatile native_gui_rectangle *)(r),x,y))return WIN_HT_VSCROLL;}
    if(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_CAPTION) {
        unsigned caption=(unsigned)native_gui_messagebox_GetMainWinMetrics(5),iconx=0,icony=0;
        if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND&&W(GUI_WINDOW_ADDR(window,icon))){iconx=(unsigned)native_gui_messagebox_GetMainWinMetrics(6);icony=(unsigned)native_gui_messagebox_GetMainWinMetrics(7);}
        cap[0]=W(GUI_WINDOW_ADDR(window,outer.left))+border;cap[1]=W(GUI_WINDOW_ADDR(window,outer.top))+border;cap[2]=W(GUI_WINDOW_ADDR(window,outer.right))-border;cap[3]=cap[1]+caption;
        if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND&&W(GUI_WINDOW_ADDR(window,icon))) {part[0]=cap[0];part[1]=cap[1];part[2]=cap[0]+iconx;part[3]=cap[1]+icony;if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return WIN_HT_ICON;}
        unsigned m=(unsigned)native_gui_messagebox_GetMainWinMetrics(23);part[0]=cap[2]-m;part[1]=cap[1];part[2]=cap[2];part[3]=cap[1]+(unsigned)native_gui_messagebox_GetMainWinMetrics(22);
        if(!(W(GUI_WINDOW_ADDR(window,extra_style))&WIN_WS_EX_NOCLOSEBOX)) {if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return WIN_HT_CLOSEBUTTON;part[0]-=(unsigned)native_gui_messagebox_GetMainWinMetrics(23);part[0]-=(unsigned)native_gui_messagebox_GetMainWinMetrics(24)*2;}
        if(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_MAXIMIZEBOX) {part[2]=part[0]+(unsigned)native_gui_messagebox_GetMainWinMetrics(23);if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return WIN_HT_MAXBUTTON;part[0]-=(unsigned)native_gui_messagebox_GetMainWinMetrics(23);part[0]-=(unsigned)native_gui_messagebox_GetMainWinMetrics(24);}
        if(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_MINIMIZEBOX) {part[2]=part[0]+(unsigned)native_gui_messagebox_GetMainWinMetrics(23);if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return WIN_HT_MINBUTTON;}
        if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND&&W(GUI_WINDOW_ADDR(window,menu))) {part[0]=cap[0];part[1]=cap[3]+1;part[2]=cap[2];part[3]=part[1]+(unsigned)native_gui_messagebox_GetMainWinMetrics(8);part[3]+=(unsigned)native_gui_messagebox_GetMainWinMetrics(10)*2;if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return WIN_HT_MENUBAR;}
        return native_gui_PtInRect((const volatile native_gui_rectangle *)(cap),x,y)?WIN_HT_CAPTION:WIN_HT_BORDER;
    }
    cap[0]=W(GUI_WINDOW_ADDR(window,outer.left))+border;cap[1]=W(GUI_WINDOW_ADDR(window,outer.top))+border;cap[2]=W(GUI_WINDOW_ADDR(window,outer.right))-border;cap[3]=cap[1];
    if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND&&W(GUI_WINDOW_ADDR(window,menu))) {part[0]=cap[0];part[1]=cap[3]+1;part[2]=cap[2];part[3]=part[1]+(unsigned)native_gui_messagebox_GetMainWinMetrics(8);part[3]+=(unsigned)native_gui_messagebox_GetMainWinMetrics(10)*2;if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return WIN_HT_MENUBAR;}
    return WIN_HT_BORDER;
}
FN(native_gui_default_20_5f)
unsigned native_gui_default_20_5f(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    switch(message) {
    case WIN_MSG_NCHITTEST:if(native_gui_PtInRect((const volatile native_gui_rectangle *)(GUI_WINDOW_ADDR(window,client.left)),(int)wp,(int)lp))return WIN_HT_CLIENT;return native_gui_geometry_NonClientHit(window,(int)wp,(int)lp);
    case WIN_MSG_CHANGESIZE:native_gui_geometry_UpdateClient(window,wp,lp);return 0;
    case WIN_MSG_QUERYNCRECT:native_gui_geometry_CopyOuter(window,lp);return 0;
    case WIN_MSG_QUERYCLIENTAREA:native_gui_geometry_CopyClient(window,lp);return 0;
    case WIN_MSG_SIZECHANGING:native_runtime_memcpy(lp,wp,16);return 0;
    case WIN_MSG_SETFOCUS:case WIN_MSG_KILLFOCUS:{unsigned child=W(GUI_WINDOW_ADDR(window,keyboard_focus));if(child)native_gui_SendMessage(child,message,wp,lp);return 0;}
    case WIN_MSG_MOUSEACTIVE:
        if(H(GUI_WINDOW_ADDR(window,kind))!=DESKTOP_CONTROL_KIND||(W(GUI_WINDOW_ADDR(window,style))&WIN_WS_DISABLED))return 0;
        {unsigned parent=W(GUI_WINDOW_ADDR(window,parent)),old=W(GUI_WINDOW_ADDR(parent,keyboard_focus));
        if(old==window)return 0;
        if(old){native_gui_SendMessage(old,WIN_MSG_ACTIVE,0,0);old=W(GUI_WINDOW_ADDR(W(GUI_WINDOW_ADDR(window,parent)),keyboard_focus));native_gui_SendMessage(old,WIN_MSG_KILLFOCUS,0,0);}
        W(GUI_WINDOW_ADDR(W(GUI_WINDOW_ADDR(window,parent)),keyboard_focus))=window;native_gui_SendMessage(window,WIN_MSG_ACTIVE,1,0);native_gui_SendMessage(window,WIN_MSG_SETFOCUS,0,1);return 0;}
    default:return 0;
    }
}
