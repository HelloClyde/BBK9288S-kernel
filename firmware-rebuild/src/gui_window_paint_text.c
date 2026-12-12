/* SPDX-License-Identifier: Apache-2.0 - isolated painting and text policy. */
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define W(a) (*(volatile unsigned*)(a))
#define B(a) (*(volatile unsigned char*)(a))
#define H(a) (*(volatile unsigned short*)(a))
#define S(a) ((int)(a))
extern unsigned native_gui_GetWindowElementColor(unsigned);
extern unsigned native_gui_SetBrushColor(unsigned,unsigned);
extern unsigned native_gui_SetTextColor(unsigned,unsigned);
extern unsigned native_gui_GetActiveWindow(void);
extern int native_gui_SendNotifyMessage(int,int,unsigned,unsigned);
extern unsigned native_runtime_memcpy(unsigned,unsigned,unsigned);
extern unsigned native_runtime_strlen(unsigned);
extern unsigned native_runtime_strcpy(unsigned,unsigned);
extern void native_gui_caption_free(unsigned);
extern volatile unsigned native_gui_default_font_target;
extern unsigned native_gui_geometry_Border(unsigned);
extern unsigned native_gui_geometry_HScrollRect(unsigned,unsigned);
extern unsigned native_gui_geometry_VScrollRect(unsigned,unsigned);
extern int native_gui_backend_GetMetric(int);
extern unsigned native_gui_backend_SetPenColor(unsigned,unsigned);
extern unsigned native_gui_backend_SetBkColor(unsigned,unsigned);
void native_gui_backend_Rectangle(int,int,int,int,int);
#include "native_gui_image_area.h"
static inline void native_gui_backend_DrawBitmap(unsigned a0,unsigned a1,unsigned a2,unsigned a3,unsigned a4,unsigned a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
extern void native_gui_backend_FillBox(int,int,int,int,int);
void native_gui_backend_DrawBox(int,int,int,int,int,int);
void native_gui_backend_DrawBoxRaised(int,int,int,int,int,int);
struct native_gui_device_context;
#include "native_gui_rectangles.h"
extern void native_gui_backend_SelectClipRect(volatile struct native_gui_device_context*,const volatile native_gui_rectangle*);
extern void native_gui_backend_ScreenToClient(unsigned,volatile int*,volatile int*);
extern int native_gui_backend_DrawText(int,int,int,const signed char*,int);
#include "native_gui_menu_paint.h"
static inline void native_gui_backend_PaintMenu(unsigned w,unsigned d,unsigned r)
{native_gui_menu_Paint(w,(int)d,(const volatile native_gui_rectangle*)r);}
FN(native_gui_paint_Border)
void native_gui_paint_Border(unsigned window,unsigned dc)
{
    unsigned style=W(window+36);
    if(style&0x400000){
        unsigned width=W(window+12)-W(window+4),height=W(window+16)-W(window+8);
        if(style&0x40000000)native_gui_backend_DrawBoxRaised(dc,0,0,width,height,~0u);
        else native_gui_backend_DrawBox(dc,0,0,width,height,~0u);
    }else if(W(window+36)&0x300000){
        unsigned color=native_gui_GetWindowElementColor(6);native_gui_backend_SetPenColor(dc,color);
        unsigned width=W(window+12)-W(window+4),height=W(window+16)-W(window+8);
        native_gui_backend_Rectangle(dc,0,0,width,height);
    }
}
FN(native_gui_paint_Scrolls)
void native_gui_paint_Scrolls(unsigned window,unsigned dc)
{
    unsigned v[4]={0},h[4]={0};
    native_gui_geometry_Border(window);native_gui_geometry_VScrollRect(window,(unsigned)v);
    unsigned wx=W(window+4),wy=W(window+8);v[0]-=wx;v[1]-=wy;v[2]-=wx;v[3]-=wy;
    native_gui_geometry_HScrollRect(window,(unsigned)h);wx=W(window+4);wy=W(window+8);h[0]-=wx;h[1]-=wy;h[2]-=wx;h[3]-=wy;
    if((W(window+36)&0x40000)&&!(B(window+180)&2)){
        unsigned width=h[2]-h[0]+1;
        if((W(window+36)&0x80000)&&!(B(window+152)&2))width+=(unsigned)native_gui_backend_GetMetric(25);
        unsigned color=native_gui_GetWindowElementColor(0x21);native_gui_SetBrushColor(dc,color);
        native_gui_backend_FillBox((int)(dc),(int)(h[0]),(int)(h[1]),(int)(width),(int)(h[3]-h[1]+1));
        unsigned bitmap=(B(window+180)&1)?0x209a7ec:0x209a7b8;
        unsigned mx=(unsigned)native_gui_backend_GetMetric(27),my=(unsigned)native_gui_backend_GetMetric(28);
        native_gui_backend_DrawBitmap(dc,h[0],h[1],mx,my,bitmap);
        bitmap=(B(window+180)&1)?0x209a820:0x209a854;
        unsigned right=h[2]-(unsigned)native_gui_backend_GetMetric(27)+1;
        mx=(unsigned)native_gui_backend_GetMetric(27);my=(unsigned)native_gui_backend_GetMetric(28);
        native_gui_backend_DrawBitmap(dc,right,h[1],mx,my,bitmap);
        unsigned pos=(unsigned)native_gui_backend_GetMetric(27)+h[0]+W(window+172);
        unsigned end=pos+W(window+176),limit=h[2]-(unsigned)native_gui_backend_GetMetric(26);
        if(S(end)>S(limit))pos=h[2]-W(window+176)-(unsigned)native_gui_backend_GetMetric(26)+1;
        if(!(B(window+180)&1))native_gui_backend_DrawBox(dc,pos,h[1],pos+W(window+176)-1,h[3],~0u);
    }
    if((W(window+36)&0x80000)&&!(B(window+152)&2)){
        unsigned color=native_gui_GetWindowElementColor(0x21);native_gui_SetBrushColor(dc,color);
        native_gui_backend_FillBox((int)(dc),(int)(v[0]),(int)(v[1]),(int)(v[2]-v[0]+1),(int)(v[3]-v[1]+1));
        unsigned bitmap=(B(window+152)&1)?0x209a71c:0x209a6e8;
        unsigned mx=(unsigned)native_gui_backend_GetMetric(25),my=(unsigned)native_gui_backend_GetMetric(26);
        native_gui_backend_DrawBitmap(dc,v[0],v[1],mx,my,bitmap);
        bitmap=(B(window+152)&1)?0x209a784:0x209a750;
        unsigned bottom=v[3]-(unsigned)native_gui_backend_GetMetric(26)+1;
        mx=(unsigned)native_gui_backend_GetMetric(25);my=(unsigned)native_gui_backend_GetMetric(26);
        native_gui_backend_DrawBitmap(dc,v[0],bottom,mx,my,bitmap);
        unsigned pos=(unsigned)native_gui_backend_GetMetric(26)+v[1]+W(window+144);
        unsigned end=pos+W(window+148),limit=v[3]-(unsigned)native_gui_backend_GetMetric(26);
        if(S(end)>S(limit))pos=v[3]-W(window+148)-(unsigned)native_gui_backend_GetMetric(26)+1;
        if(!(B(window+152)&1))native_gui_backend_DrawBox(dc,v[0],pos,v[2],pos+W(window+148)-1,~0u);
    }
}
FN(native_gui_paint_Caption)
void native_gui_paint_Caption(unsigned window,unsigned dc,unsigned active)
{
    unsigned border=0,iconx=0,icony=0;
    if(W(window+36)&0x400000)border=(unsigned)native_gui_backend_GetMetric(2);
    else if(W(window+36)&0x200000){
        border=(unsigned)native_gui_backend_GetMetric(3);
        unsigned color=native_gui_GetWindowElementColor(active?7:6);native_gui_backend_SetPenColor(dc,color);
        for(unsigned i=1;S(i)<S(border);++i){
            unsigned right=W(window+12)-W(window+4)-i-1,bottom=W(window+16)-W(window+8)-i-1;
            native_gui_backend_Rectangle(dc,i,i,right,bottom);
        }
    }else if(W(window+36)&0x100000)border=(unsigned)native_gui_backend_GetMetric(4);
    if(!(W(window+36)&0x20000000))return;
    if(W(window+52)){iconx=(unsigned)native_gui_backend_GetMetric(6);icony=(unsigned)native_gui_backend_GetMetric(7);}
    unsigned caption=(unsigned)native_gui_backend_GetMetric(5);
    unsigned right=W(window+12)-W(window+4)-border;
    unsigned rect[4]={border,border,right,border+caption+1};native_gui_backend_SelectClipRect((volatile struct native_gui_device_context*)dc,(const volatile native_gui_rectangle*)rect);
    unsigned color=native_gui_GetWindowElementColor(active?2:0);native_gui_SetBrushColor(dc,color);
    native_gui_backend_FillBox((int)(dc),(int)(border),(int)(border),(int)(W(window+12)-W(window+4)-border+1),(int)(caption));
    unsigned icon=W(window+52);if(icon)native_gui_backend_DrawBitmap(dc,border,border,iconx,icony,icon);
    color=native_gui_GetWindowElementColor(active?3:1);native_gui_SetTextColor(dc,color);
    color=native_gui_GetWindowElementColor(active?2:0);native_gui_backend_SetBkColor(dc,color);
    native_gui_backend_DrawText((int)dc,(int)(border+iconx+2),(int)(border+3),(const signed char*)W(window+120),-1);
    unsigned bw=(unsigned)native_gui_backend_GetMetric(23),x=right-bw;
    unsigned by=(unsigned)native_gui_backend_GetMetric(22),bh;
    if(S(by)<S(caption)){by=border+(unsigned)(S(caption-by)>>1);bh=(unsigned)native_gui_backend_GetMetric(22);}
    else{by=border;bh=icony;}
    if(!(W(window+40)&0x20000000)){
        native_gui_backend_DrawBitmap(dc,x,by,bw,bh,0x209aedc);
        x-=(unsigned)native_gui_backend_GetMetric(23);x-=(unsigned)native_gui_backend_GetMetric(24)*2;
    }
    unsigned style=W(window+36);
    if(style&0x10000){
        unsigned bitmap=(style&0x1000000)?0x209af24:0x209ae4c;
        native_gui_backend_DrawBitmap(dc,x,by,bw,bh,bitmap);
        x-=(unsigned)native_gui_backend_GetMetric(23);x-=(unsigned)native_gui_backend_GetMetric(24);
    }
    if(W(window+36)&0x20000)native_gui_backend_DrawBitmap(dc,x,by,bw,bh,0x209ae94);
}
FN(native_gui_paint_Background)
void native_gui_paint_Background(unsigned window,unsigned dc,unsigned rect)
{
    unsigned owned=0,r[4];
    if(!dc){dc=(unsigned)native_gui_GetClientDC(window);owned=1;}
    if(rect){
        native_runtime_memcpy((unsigned)r,rect,16);
        if(H(window+2)==0x11){native_gui_backend_ScreenToClient(window,(volatile int*)r,(volatile int*)(r+1));native_gui_backend_ScreenToClient(window,(volatile int*)(r+2),(volatile int*)(r+3));}
    }else{r[0]=0;r[1]=0;r[2]=W(window+28)-W(window+20);r[3]=W(window+32)-W(window+24);}
    native_gui_SetBrushColor(dc,W(window+44));
    native_gui_backend_FillBox((int)(dc),(int)(r[0]),(int)(r[1]),(int)(r[2]-r[0]+1),(int)(r[3]-r[1]+1));
    if(owned)native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);
}
FN(native_gui_paint_NonClient)
void native_gui_paint_NonClient(unsigned window,unsigned dc,unsigned rect)
{
    unsigned owned=0;if(!dc){dc=(unsigned)native_gui_GetDC(window);owned=1;}
    if(rect)native_gui_backend_SelectClipRect((volatile struct native_gui_device_context*)dc,(const volatile native_gui_rectangle*)rect);
    native_gui_paint_Border(window,dc);native_gui_paint_Scrolls(window,dc);
    unsigned active=0;
    if(H(window+2)==0x11){
        if(!(W(window+36)&0x4000000)&&native_gui_GetActiveWindow()==window)active=1;
        native_gui_paint_Caption(window,dc,active);native_gui_backend_PaintMenu(window,dc,rect);
    }else{
        if(!(W(window+36)&0x4000000)&&W(W(window+188)+196)==window)active=1;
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
    case 0xb2:native_gui_paint_NonClient(window,wp,lp);break;
    case 0xb0:native_gui_paint_Background(window,wp,lp);break;
    case 0xb3:native_gui_paint_CaptionWithDC(window,wp);break;
    case 0xb1:native_gui_EmptyClipRgn((volatile struct native_gui_clip_region*)(window+64));break;
    }
    return 0;
}
FN(native_gui_default_120_13f)
unsigned native_gui_default_120_13f(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0x135:
        if(W(window+36)&0x4000000){if(wp)W(window+36)&=0xfbffffff;}
        else if(!wp)W(window+36)|=0x4000000;
        return 0;
    case 0x121:if(wp==0xf060)native_gui_SendNotifyMessage(window,0x66,0,0);return 0;
    case 0x132:{unsigned text=W(window+120);return text?native_runtime_strlen(text):0;}
    case 0x133:{
        if(!W(window+120))return 0;
        unsigned len=native_runtime_strlen(W(window+120));
        if(len<wp)wp=native_runtime_strlen(W(window+120));
        native_runtime_memcpy(lp,W(window+120),wp);B(lp+wp)=0;return wp;}
    case 0x134:{
        if(H(window+2)==0x12)return 0;
        native_gui_caption_free(W(window+120));
        unsigned len=native_runtime_strlen(lp),text=native_gui_caption_alloc((int)len);W(window+120)=text;native_runtime_strcpy(text,lp);
        unsigned dc=(unsigned)native_gui_GetDC(window);
        unsigned active=native_gui_GetActiveWindow();native_gui_paint_Caption(window,dc,active==window);native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);return 0;}
    case 0x120:
        if(native_gui_default_font_target){
            unsigned id=wp>>16;
            if(id==0x100)native_gui_SendMessage(native_gui_default_font_target,0x136,0,0);
            else if(id==0x200)native_gui_SendMessage(native_gui_default_font_target,0x137,0,0);
        }
        return 0;
    default:return 0;
    }
}
