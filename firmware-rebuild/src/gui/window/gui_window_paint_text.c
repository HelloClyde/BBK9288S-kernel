/* SPDX-License-Identifier: Apache-2.0 - isolated painting and text policy. */
#include "native_gui_message_calls.h"
#include "native_gui_text_calls.h"
#include "native_gui_window_calls.h"
#include "native_window_fields.h"
#include "native_default_window_protocol.h"
#include "native_gui_core_resources.h"
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define W(a) (*(volatile unsigned*)(a))
#define B(a) (*(volatile unsigned char*)(a))
#define H(a) (*(volatile unsigned short*)(a))
#define S(a) ((int)(a))
extern unsigned native_gui_SetBrushColor(unsigned,unsigned);
extern unsigned native_gui_SetTextColor(unsigned,unsigned);
extern unsigned native_gui_GetActiveWindow(void);
#include "native_runtime_bytes.h"
extern volatile unsigned native_gui_desk_pinned;
extern unsigned native_gui_geometry_Border(unsigned);
extern unsigned native_gui_geometry_HScrollRect(unsigned,unsigned);
extern unsigned native_gui_geometry_VScrollRect(unsigned,unsigned);
#include "native_gui_window_drawing.h"
#include "native_gui_frames.h"
#include "native_gui_image_area.h"
#include "native_gui_fillbox.h"
#include "native_gui_menu_paint.h"
FN(native_gui_paint_Border)
void native_gui_paint_Border(unsigned window,unsigned dc)
{
    unsigned style=W(GUI_WINDOW_ADDR(window,style));
    if(style&DEFAULT_WS_BORDER){
        unsigned width=W(GUI_WINDOW_ADDR(window,outer.right))-W(GUI_WINDOW_ADDR(window,outer.left)),height=W(GUI_WINDOW_ADDR(window,outer.bottom))-W(GUI_WINDOW_ADDR(window,outer.top));
        if(style&DEFAULT_WS_CHILD)native_gui_Draw3DDownFrame(dc,0,0,width,height,~0u);
        else native_gui_Draw3DUpFrame(dc,0,0,width,height,~0u);
    }else if(W(GUI_WINDOW_ADDR(window,style))&(DEFAULT_WS_THICKFRAME|DEFAULT_WS_THINFRAME)){
        unsigned color=native_gui_GetWindowElementColor(6);native_gui_SetPenColor(dc,color);
        unsigned width=W(GUI_WINDOW_ADDR(window,outer.right))-W(GUI_WINDOW_ADDR(window,outer.left)),height=W(GUI_WINDOW_ADDR(window,outer.bottom))-W(GUI_WINDOW_ADDR(window,outer.top));
        native_gui_Rectangle(dc,0,0,width,height);
    }
}
FN(native_gui_paint_Scrolls)
void native_gui_paint_Scrolls(unsigned window,unsigned dc)
{
    unsigned v[4]={0},h[4]={0};
    native_gui_geometry_Border(window);native_gui_geometry_VScrollRect(window,(unsigned)v);
    unsigned wx=W(GUI_WINDOW_ADDR(window,outer.left)),wy=W(GUI_WINDOW_ADDR(window,outer.top));v[0]-=wx;v[1]-=wy;v[2]-=wx;v[3]-=wy;
    native_gui_geometry_HScrollRect(window,(unsigned)h);
    wx=W(GUI_WINDOW_ADDR(window,outer.left));wy=W(GUI_WINDOW_ADDR(window,outer.top));h[0]-=wx;h[1]-=wy;h[2]-=wx;h[3]-=wy;
    if((W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_HSCROLL)&&!(B(GUI_WINDOW_ADDR(window,horizontal.flags))&2)){
        unsigned width=h[2]-h[0]+1;
        if((W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_VSCROLL)&&!(B(GUI_WINDOW_ADDR(window,vertical.flags))&2))width+=(unsigned)native_gui_messagebox_GetMainWinMetrics(25);
        unsigned color=native_gui_GetWindowElementColor(0x21);native_gui_SetBrushColor(dc,color);
        native_gui_FillBox((int)(dc),(int)(h[0]),(int)(h[1]),(int)(width),(int)(h[3]-h[1]+1));
        unsigned bitmap=(B(GUI_WINDOW_ADDR(window,horizontal.flags))&1)?GUI_CONTROL_IMAGE(left_alt):GUI_CONTROL_IMAGE(left);
        unsigned mx=(unsigned)native_gui_messagebox_GetMainWinMetrics(27),my=(unsigned)native_gui_messagebox_GetMainWinMetrics(28);
        native_gui_PutImageArea((int)dc,(int)h[0],(int)h[1],(int)mx,(int)my,(unsigned char*)bitmap);
        bitmap=(B(GUI_WINDOW_ADDR(window,horizontal.flags))&1)?GUI_CONTROL_IMAGE(right):GUI_CONTROL_IMAGE(right_alt);
        unsigned right=h[2]-(unsigned)native_gui_messagebox_GetMainWinMetrics(27)+1;
        mx=(unsigned)native_gui_messagebox_GetMainWinMetrics(27);my=(unsigned)native_gui_messagebox_GetMainWinMetrics(28);
        native_gui_PutImageArea((int)dc,(int)right,(int)h[1],(int)mx,(int)my,(unsigned char*)bitmap);
        unsigned pos=(unsigned)native_gui_messagebox_GetMainWinMetrics(27)+h[0]+W(GUI_WINDOW_ADDR(window,horizontal.thumb_position));
        unsigned end=pos+W(GUI_WINDOW_ADDR(window,horizontal.thumb_length)),limit=h[2]-(unsigned)native_gui_messagebox_GetMainWinMetrics(26);
        if(S(end)>S(limit))pos=h[2]-W(GUI_WINDOW_ADDR(window,horizontal.thumb_length))-(unsigned)native_gui_messagebox_GetMainWinMetrics(26)+1;
        if(!(B(GUI_WINDOW_ADDR(window,horizontal.flags))&1))native_gui_Draw3DUpFrame(dc,pos,h[1],pos+W(GUI_WINDOW_ADDR(window,horizontal.thumb_length))-1,h[3],~0u);
    }
    if((W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_VSCROLL)&&!(B(GUI_WINDOW_ADDR(window,vertical.flags))&2)){
        unsigned color=native_gui_GetWindowElementColor(0x21);native_gui_SetBrushColor(dc,color);
        native_gui_FillBox((int)(dc),(int)(v[0]),(int)(v[1]),(int)(v[2]-v[0]+1),(int)(v[3]-v[1]+1));
        unsigned bitmap=(B(GUI_WINDOW_ADDR(window,vertical.flags))&1)?GUI_CONTROL_IMAGE(up_alt):GUI_CONTROL_IMAGE(up);
        unsigned mx=(unsigned)native_gui_messagebox_GetMainWinMetrics(25),my=(unsigned)native_gui_messagebox_GetMainWinMetrics(26);
        native_gui_PutImageArea((int)dc,(int)v[0],(int)v[1],(int)mx,(int)my,(unsigned char*)bitmap);
        bitmap=(B(GUI_WINDOW_ADDR(window,vertical.flags))&1)?GUI_CONTROL_IMAGE(down_alt):GUI_CONTROL_IMAGE(down);
        unsigned bottom=v[3]-(unsigned)native_gui_messagebox_GetMainWinMetrics(26)+1;
        mx=(unsigned)native_gui_messagebox_GetMainWinMetrics(25);my=(unsigned)native_gui_messagebox_GetMainWinMetrics(26);
        native_gui_PutImageArea((int)dc,(int)v[0],(int)bottom,(int)mx,(int)my,(unsigned char*)bitmap);
        unsigned pos=(unsigned)native_gui_messagebox_GetMainWinMetrics(26)+v[1]+W(GUI_WINDOW_ADDR(window,vertical.thumb_position));
        unsigned end=pos+W(GUI_WINDOW_ADDR(window,vertical.thumb_length)),limit=v[3]-(unsigned)native_gui_messagebox_GetMainWinMetrics(26);
        if(S(end)>S(limit))pos=v[3]-W(GUI_WINDOW_ADDR(window,vertical.thumb_length))-(unsigned)native_gui_messagebox_GetMainWinMetrics(26)+1;
        if(!(B(GUI_WINDOW_ADDR(window,vertical.flags))&1))native_gui_Draw3DUpFrame(dc,v[0],pos,v[2],pos+W(GUI_WINDOW_ADDR(window,vertical.thumb_length))-1,~0u);
    }
}
FN(native_gui_paint_Caption)
void native_gui_paint_Caption(unsigned window,unsigned dc,unsigned active)
{
    unsigned border=0,iconx=0,icony=0;
    if(W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_BORDER)border=(unsigned)native_gui_messagebox_GetMainWinMetrics(2);
    else if(W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_THICKFRAME){
        border=(unsigned)native_gui_messagebox_GetMainWinMetrics(3);
        unsigned color=native_gui_GetWindowElementColor(active?7:6);native_gui_SetPenColor(dc,color);
        for(unsigned i=1;S(i)<S(border);++i){
            unsigned right=W(GUI_WINDOW_ADDR(window,outer.right))-W(GUI_WINDOW_ADDR(window,outer.left))-i-1,bottom=W(GUI_WINDOW_ADDR(window,outer.bottom))-W(GUI_WINDOW_ADDR(window,outer.top))-i-1;
            native_gui_Rectangle(dc,i,i,right,bottom);
        }
    }else if(W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_THINFRAME)border=(unsigned)native_gui_messagebox_GetMainWinMetrics(4);
    if(!(W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_CAPTION))return;
    if(W(GUI_WINDOW_ADDR(window,icon))){iconx=(unsigned)native_gui_messagebox_GetMainWinMetrics(6);icony=(unsigned)native_gui_messagebox_GetMainWinMetrics(7);}
    unsigned caption=(unsigned)native_gui_messagebox_GetMainWinMetrics(5);
    unsigned right=W(GUI_WINDOW_ADDR(window,outer.right))-W(GUI_WINDOW_ADDR(window,outer.left))-border;
    unsigned rect[4]={border,border,right,border+caption+1};native_gui_ClipRectIntersect((volatile struct native_gui_device_context*)dc,(const volatile native_gui_rectangle*)rect);
    unsigned color=native_gui_GetWindowElementColor(active?2:0);native_gui_SetBrushColor(dc,color);
    native_gui_FillBox((int)(dc),(int)(border),(int)(border),(int)(W(GUI_WINDOW_ADDR(window,outer.right))-W(GUI_WINDOW_ADDR(window,outer.left))-border+1),(int)(caption));
    unsigned icon=W(GUI_WINDOW_ADDR(window,icon));if(icon)native_gui_PutImageArea((int)dc,(int)border,(int)border,(int)iconx,(int)icony,(unsigned char*)icon);
    color=native_gui_GetWindowElementColor(active?3:1);native_gui_SetTextColor(dc,color);
    color=native_gui_GetWindowElementColor(active?2:0);native_gui_SetBkColor(dc,color);
    native_gui_TextOutLen((int)dc,(int)(border+iconx+2),(int)(border+3),(const signed char*)W(GUI_WINDOW_ADDR(window,caption)),-1);
    unsigned bw=(unsigned)native_gui_messagebox_GetMainWinMetrics(23),x=right-bw;
    unsigned by=(unsigned)native_gui_messagebox_GetMainWinMetrics(22),bh;
    if(S(by)<S(caption)){by=border+(unsigned)(S(caption-by)>>1);bh=(unsigned)native_gui_messagebox_GetMainWinMetrics(22);}
    else{by=border;bh=icony;}
    if(!(W(GUI_WINDOW_ADDR(window,extra_style))&DEFAULT_WS_EX_NOCLOSEBOX)){
        native_gui_PutImageArea((int)dc,(int)x,(int)by,(int)bw,(int)bh,(unsigned char*)GUI_CONTROL_IMAGE(close));
        x-=(unsigned)native_gui_messagebox_GetMainWinMetrics(23);x-=(unsigned)native_gui_messagebox_GetMainWinMetrics(24)*2;
    }
    unsigned style=W(GUI_WINDOW_ADDR(window,style));
    if(style&DEFAULT_WS_MAXIMIZEBOX){
        unsigned bitmap=(style&DEFAULT_WS_MAXIMIZE)?GUI_CONTROL_IMAGE(glyph_25):GUI_CONTROL_IMAGE(maximize);
        native_gui_PutImageArea((int)dc,(int)x,(int)by,(int)bw,(int)bh,(unsigned char*)bitmap);
        x-=(unsigned)native_gui_messagebox_GetMainWinMetrics(23);x-=(unsigned)native_gui_messagebox_GetMainWinMetrics(24);
    }
    if(W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_MINIMIZEBOX)native_gui_PutImageArea((int)dc,(int)x,(int)by,(int)bw,(int)bh,(unsigned char*)GUI_CONTROL_IMAGE(minimize));
}
FN(native_gui_paint_Background)
void native_gui_paint_Background(unsigned window,unsigned dc,unsigned rect)
{
    unsigned owned=0,r[4];
    if(!dc){dc=(unsigned)native_gui_GetClientDC(window);owned=1;}
    if(rect){
        native_runtime_memcpy((unsigned)r,rect,16);
        if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND){native_gui_ScreenToClient((int)window,(int*)r,(int*)(r+1));native_gui_ScreenToClient((int)window,(int*)(r+2),(int*)(r+3));}
    }else{r[0]=0;r[1]=0;r[2]=W(GUI_WINDOW_ADDR(window,client.right))-W(GUI_WINDOW_ADDR(window,client.left));r[3]=W(GUI_WINDOW_ADDR(window,client.bottom))-W(GUI_WINDOW_ADDR(window,client.top));}
    native_gui_SetBrushColor(dc,W(GUI_WINDOW_ADDR(window,background)));
    native_gui_FillBox((int)(dc),(int)(r[0]),(int)(r[1]),(int)(r[2]-r[0]+1),(int)(r[3]-r[1]+1));
    if(owned)native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);
}
FN(native_gui_paint_NonClient)
void native_gui_paint_NonClient(unsigned window,unsigned dc,unsigned rect)
{
    unsigned owned=0;if(!dc){dc=(unsigned)native_gui_GetDC(window);owned=1;}
    if(rect)native_gui_ClipRectIntersect((volatile struct native_gui_device_context*)dc,(const volatile native_gui_rectangle*)rect);
    native_gui_paint_Border(window,dc);native_gui_paint_Scrolls(window,dc);
    unsigned active=0;
    if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND){
        if(!(W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_DISABLED)&&native_gui_GetActiveWindow()==window)active=1;
        native_gui_paint_Caption(window,dc,active);native_gui_menu_Paint(window,(int)dc,(const volatile native_gui_rectangle*)rect);
    }else{
        if(!(W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_DISABLED)&&W(GUI_WINDOW_ADDR(W(GUI_WINDOW_ADDR(window,parent)),keyboard_focus))==window)active=1;
        native_gui_paint_Caption(window,dc,active);
    }
    if(owned)native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);
}
FN(native_gui_paint_CaptionWithDC)
void native_gui_paint_CaptionWithDC(unsigned window,unsigned active)
{
    unsigned dc=(unsigned)native_gui_GetDC(window);native_gui_paint_Caption(window,dc,active);native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);
}
FN(native_gui_default_a0_cf)
unsigned native_gui_default_a0_cf(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    switch(message){
    case DEFAULT_MSG_NCPAINT:native_gui_paint_NonClient(window,wp,lp);break;
    case DEFAULT_MSG_ERASEBKGND:native_gui_paint_Background(window,wp,lp);break;
    case DEFAULT_MSG_NCACTIVATE:native_gui_paint_CaptionWithDC(window,wp);break;
    case DEFAULT_MSG_PAINT:native_gui_EmptyClipRgn((volatile struct native_gui_clip_region*)(GUI_WINDOW_ADDR(window,invalid_region)));break;
    }
    return 0;
}
FN(native_gui_default_120_13f)
unsigned native_gui_default_120_13f(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    switch(message){
    case DEFAULT_MSG_ENABLE:
        if(W(GUI_WINDOW_ADDR(window,style))&DEFAULT_WS_DISABLED){if(wp)W(GUI_WINDOW_ADDR(window,style))&=~(unsigned)DEFAULT_WS_DISABLED;}
        else if(!wp)W(GUI_WINDOW_ADDR(window,style))|=DEFAULT_WS_DISABLED;
        return 0;
    case DEFAULT_MSG_SYSCOMMAND:if(wp==DEFAULT_SYSMNC_CLOSE)native_gui_SendNotifyMessage(window,DEFAULT_MSG_CLOSE,0,0);return 0;
    case DEFAULT_MSG_GETTEXTLENGTH:{unsigned text=W(GUI_WINDOW_ADDR(window,caption));return text?native_runtime_strlen(text):0;}
    case DEFAULT_MSG_GETTEXT:{
        if(!W(GUI_WINDOW_ADDR(window,caption)))return 0;
        unsigned len=native_runtime_strlen(W(GUI_WINDOW_ADDR(window,caption)));
        if(len<wp)wp=native_runtime_strlen(W(GUI_WINDOW_ADDR(window,caption)));
        native_runtime_memcpy(lp,W(GUI_WINDOW_ADDR(window,caption)),wp);
        B(lp+wp)=0;return wp;}
    case DEFAULT_MSG_SETTEXT:{
        if(H(GUI_WINDOW_ADDR(window,kind))==DESKTOP_CONTROL_KIND)return 0;
        native_gui_caption_free(W(GUI_WINDOW_ADDR(window,caption)));
        unsigned len=native_runtime_strlen(lp),text=native_gui_caption_alloc((int)len);W(GUI_WINDOW_ADDR(window,caption))=text;native_runtime_strcpy(text,lp);
        unsigned dc=(unsigned)native_gui_GetDC(window);
        unsigned active=native_gui_GetActiveWindow();native_gui_paint_Caption(window,dc,active==window);native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);return 0;}
    case DEFAULT_MSG_COMMAND:
        if(native_gui_desk_pinned){
            /* Factory behavior: the signal describes the Edit control.
             * The forwarded focus message is addressed to the pinned window. */
            unsigned signal=wp>>16;
            if(signal==DEFAULT_SIG_EDIT_SETFOCUS)
                native_gui_SendMessage(native_gui_desk_pinned,DEFAULT_MSG_EDIT_LOSTFOCUS,0,0);
            else if(signal==DEFAULT_SIG_EDIT_KILLFOCUS)
                native_gui_SendMessage(native_gui_desk_pinned,DEFAULT_MSG_EDIT_GOTFOCUS,0,0);
        }
        return 0;
    default:return 0;
    }
}
