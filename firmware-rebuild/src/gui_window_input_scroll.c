/* SPDX-License-Identifier: Apache-2.0 - isolated input/scroll/menu C policy. */
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define W(a) (*(volatile unsigned*)(a))
#define B(a) (*(volatile unsigned char*)(a))
#define H(a) (*(volatile unsigned short*)(a))
#define S(a) ((int)(a))
extern volatile unsigned native_gui_default_input_state[];
extern volatile unsigned native_gui_scroll_drag_state[];
extern volatile unsigned native_gui_input_driver_pointer;
extern unsigned native_gui_geometry_ChildAt(unsigned,int,int,unsigned);
extern unsigned native_gui_geometry_CaptionPartGeometry(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_geometry_HScrollRect(unsigned,unsigned);
extern unsigned native_gui_geometry_VScrollRect(unsigned,unsigned);
extern unsigned native_gui_geometry_HScrollHit(unsigned,int,int);
extern unsigned native_gui_geometry_VScrollHit(unsigned,int,int);
extern int native_gui_PostMessage(int,int,unsigned,unsigned);
extern unsigned native_gui_SetCapture(unsigned);
extern void native_gui_ReleaseCapture(void);
extern void native_gui_after_cleanup(unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_GetWindowElementColor(unsigned);
extern int native_gui_backend_GetMetric(int);
extern unsigned native_gui_backend_SetPenColor(unsigned,unsigned);
void native_gui_backend_Rectangle(int,int,int,int,int);
#include "native_gui_image_area.h"
static inline void native_gui_backend_DrawBitmap(unsigned a0,unsigned a1,unsigned a2,unsigned a3,unsigned a4,unsigned a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
#include "native_gui_menu_lifecycle.h"
static inline unsigned native_gui_backend_SetMenuItemState(unsigned w,int at,unsigned flags)
{return native_gui_HiliteMenuBarItem((int)w,at,flags);}
extern int native_gui_backend_MenuHit(unsigned,int,int);
extern unsigned native_gui_backend_TrackMenuBar(unsigned,int);
extern unsigned native_gui_backend_TrackPopupMenu(unsigned,unsigned,int,int,unsigned);
#include "native_runtime_integer.h"
static unsigned post_zero(unsigned a,int b,unsigned c,unsigned d){native_gui_PostMessage(a,b,c,d);return 0;}
static unsigned packed(unsigned x,unsigned y){return(x&65535)|(y<<16);}
FN(native_gui_input_transition)
unsigned native_gui_input_transition(unsigned window,unsigned message,unsigned wp,unsigned x,unsigned y)
{
    unsigned hit=0,capturehit=0,localx=0,localy=0,child=0;
    if(message==0x165){
        if(native_gui_default_input_state[1])native_gui_ReleaseCapture();
        native_gui_default_input_state[1]=0;
        unsigned p=native_gui_input_driver_pointer;((void(*)(void))W(p+4))();
        p=native_gui_input_driver_pointer;((void(*)(void))W(p+8))();return 0;
    }
    unsigned capture=native_gui_default_input_state[1];
    if(capture){
        unsigned host=native_gui_default_input_state[0];x-=W(host+20);y-=W(host+24);
        capturehit=(unsigned)native_gui_SendMessage(capture,0x21,x,y);
    }else{
        child=native_gui_geometry_ChildAt(window,(int)x,(int)y,(unsigned)&hit);
        if(child){localx=x-W(child+20);localy=y-W(child+24);}
    }
    switch(message){
    case 4:
        capture=native_gui_default_input_state[1];
        if(capture)return post_zero(capture,11,capturehit,packed(x,y));
        {unsigned old=W(window+200);
        if(old!=child){
            if(old){native_gui_PostMessage(old,0x50,0,child);old=W(window+200);native_gui_PostMessage(old,11,1,packed(x,y));}
            if(child)native_gui_PostMessage(child,0x50,1,W(window+200));
            W(window+200)=child;
        }}
        if(!child){W(window+200)=0;return 0;}
        if(W(child+36)&0x4000000)return 0;
        if(hit==12){native_gui_PostMessage(child,11,12,packed(x,y));return post_zero(child,4,wp,packed(localx,localy));}
        return post_zero(child,11,hit,packed(x,y));
    case 1:case 5:
        if(!child)break;
        {unsigned disabled=W(child+36)&0x4000000;if(disabled)return 0;
        native_gui_PostMessage(child,0x32,hit,disabled);}
        if(hit==12){
            native_gui_PostMessage(child,(int)message,wp,packed(localx,localy));
            if(native_gui_default_input_state[1])native_gui_ReleaseCapture();
            native_gui_default_input_state[1]=0;return 0;
        }
        if(hit&16){native_gui_SetCapture(child);native_gui_default_input_state[0]=window;native_gui_default_input_state[1]=child;}
        else{if(native_gui_default_input_state[1])native_gui_ReleaseCapture();native_gui_default_input_state[1]=0;}
        return post_zero(child,(int)message+7,hit,packed(x,y));
    case 2:case 6:
        capture=native_gui_default_input_state[1];
        if(capture){
            native_gui_PostMessage(capture,(int)message+7,capturehit,packed(x,y));native_gui_ReleaseCapture();
            native_gui_default_input_state[0]=0;native_gui_default_input_state[1]=0;return 0;
        }
        if(!child)break;
        if(W(child+36)&0x4000000)return 0;
        if(hit==12)return post_zero(child,(int)message,wp,packed(localx,localy));
        return post_zero(child,(int)message+7,hit,packed(x,y));
    case 3:case 7:
        if(!child)break;
        if(W(child+36)&0x4000000)return 0;
        if(hit==12)return post_zero(child,(int)message,wp,packed(localx,localy));
        return post_zero(child,(int)message+7,hit,packed(x,y));
    default:return 0;
    }
    unsigned focus=W(window+196);
    return focus?post_zero(focus,(int)message+7,1,packed(x,y)):0;
}
FN(native_gui_input_PressPart)
unsigned native_gui_input_PressPart(unsigned window,unsigned hit)
{
    unsigned x,y,width,height;
    if(!native_gui_geometry_CaptionPartGeometry(window,hit,(unsigned)&x,(unsigned)&y,(unsigned)&width,(unsigned)&height))return 0;
    native_gui_SetInstantPaint(1);unsigned dc=(unsigned)native_gui_GetDC(window);
    width=width-1+x;height=height-1+y;
    unsigned color=native_gui_GetWindowElementColor(0x23);native_gui_backend_SetPenColor(dc,color);
    native_gui_backend_Rectangle(dc,x,y,width,height);
    color=native_gui_GetWindowElementColor(0x21);native_gui_backend_SetPenColor(dc,color);
    native_gui_backend_Rectangle(dc,x+1,y+1,width-1,height-1);
    native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);native_gui_SetInstantPaint(0);return 1;
}
FN(native_gui_input_RestorePart)
unsigned native_gui_input_RestorePart(unsigned window,unsigned hit)
{
    unsigned x,y,width,height,bitmap=0;
    if(!native_gui_geometry_CaptionPartGeometry(window,hit,(unsigned)&x,(unsigned)&y,(unsigned)&width,(unsigned)&height))return 0;
    native_gui_SetInstantPaint(1);unsigned dc=(unsigned)native_gui_GetDC(window);
    switch(hit){case 0x16:bitmap=0x209ae4c;break;case 0x17:bitmap=0x209ae94;break;case 0x15:bitmap=0x209aedc;break;case 0x85:bitmap=0x209a6e8;break;case 0x86:bitmap=0x209a750;break;case 0x81:bitmap=0x209a7b8;break;case 0x82:bitmap=0x209a820;break;}
    if(bitmap)native_gui_backend_DrawBitmap(dc,x,y,width,height,bitmap);
    native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);native_gui_SetInstantPaint(0);return 1;
}
FN(native_gui_input_MenuHover)
void native_gui_input_MenuHover(unsigned window,unsigned message,unsigned wp,unsigned x,unsigned y)
{
    unsigned menu=W(window+48);if(!menu)return;
    int old=(int)W(menu+8);
    if(wp==1){if(old>=0)native_gui_backend_SetMenuItemState(window,old,0);return;}
    int next=native_gui_backend_MenuHit(window,(int)x,(int)y);if(next==old)return;
    if(old>=0)native_gui_backend_SetMenuItemState(window,old,0);
    if(next>=0){W(menu+8)=(unsigned)next;W(menu+12)=1;}
    else W(menu+8)=~0u;
}
static unsigned scroll_input(unsigned window,unsigned message,unsigned x,unsigned y,unsigned horizontal)
{
    unsigned r[4];
    if(horizontal)native_gui_geometry_HScrollRect(window,(unsigned)r);else native_gui_geometry_VScrollRect(window,(unsigned)r);
    unsigned arrow=horizontal?27:26;
    r[horizontal?0:1]+=(unsigned)native_gui_backend_GetMetric((int)arrow);
    r[horizontal?2:3]-=(unsigned)native_gui_backend_GetMetric((int)arrow);
    unsigned hit=horizontal?native_gui_geometry_HScrollHit(window,(int)x,(int)y):native_gui_geometry_VScrollHit(window,(int)x,(int)y);
    unsigned scroll=window+(horizontal?156:128),coord=horizontal?x:y;
    volatile unsigned *drag=native_gui_scroll_drag_state+(horizontal?0:4);
    volatile unsigned *active=native_gui_default_input_state+(horizontal?2:4);
    if(B(scroll+24)&3)active[0]=0x80;
    if(hit==0x80&&active[0]==0x80)return 0;
    unsigned msg=horizontal?0x42:0x43;
    if(message==8){
        drag[1]=W(scroll+16);drag[2]=W(scroll+8);drag[3]=coord;active[0]=hit;active[1]=hit;
        unsigned first=horizontal?0x81:0x85;
        if(hit==first){native_gui_input_PressPart(window,hit);if(W(scroll+8)==W(scroll))return 1;drag[0]=horizontal?3:1;}
        else if(hit==first+1){native_gui_input_PressPart(window,hit);if(W(scroll+8)==W(scroll+4))return 1;drag[0]=horizontal?4:2;}
        else if(hit==first+2){if(W(scroll+8)==W(scroll))return 1;drag[0]=horizontal?7:5;}
        else if(hit==first+3){if(W(scroll+8)==W(scroll+4))return 1;drag[0]=horizontal?8:6;}
        else if(hit==0x89){drag[0]=10;return 1;}
        native_gui_SendNotifyMessage(window,(unsigned)msg,drag[0],0);
        native_gui_after_cleanup(window,message,0,packed(x,y));return 1;
    }
    if(message==9){
        if(drag[0]==10&&active[0]==0x89){
            unsigned lo=W(scroll),hi=W(scroll+4);
            unsigned candidate=native_runtime_unsigned_divide((coord+drag[1]-drag[3])*(hi-lo),r[horizontal?2:3]-r[horizontal?0:1])+lo;
            if(candidate!=drag[2]&&S(candidate)>=S(lo)&&S(candidate)<=S(hi))native_gui_SendNotifyMessage(window,(unsigned)msg,9,candidate);
            active[0]=0x80;active[1]=0x80;native_gui_after_cleanup(0,0,0,0);return 1;
        }
        if(active[0]!=0x80){native_gui_input_RestorePart(window,hit);native_gui_SendNotifyMessage(window,(unsigned)msg,11,0);native_gui_after_cleanup(0,0,0,0);}
        active[0]=0x80;active[1]=0x80;return 1;
    }
    if(message==11){
        unsigned action=drag[0];
        if(action==10&&active[0]==0x89){
            unsigned lo=W(scroll),hi=W(scroll+4);
            unsigned candidate=native_runtime_unsigned_divide((coord+drag[1]-drag[3])*(hi-lo),r[horizontal?2:3]-r[horizontal?0:1])+lo;
            if(candidate!=drag[2]&&S(candidate)>=S(lo)&&S(candidate)<=S(hi)){
                native_gui_SendNotifyMessage(window,(unsigned)msg,action,candidate);
                if(horizontal){native_gui_after_cleanup(0,0,0,0);drag[2]=candidate;}
            }
            if(!horizontal){drag[2]=candidate;native_gui_after_cleanup(0,0,0,0);}
        }else{
            unsigned hover=active[1],pressed=active[0];
            if(hover==pressed){if(hit!=hover)native_gui_input_RestorePart(window,hover);}
            else if(hit==pressed)native_gui_input_PressPart(window,hit);
        }
        active[1]=hit;return 1;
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
    if(H(window+2)==0x11&&message==11)native_gui_input_MenuHover(window,message,hit,x,y);
    if((W(window+36)&0x40000)&&native_gui_input_HScroll(window,message,x,y))return 0;
    if((W(window+36)&0x80000)&&native_gui_input_VScroll(window,message,x,y))return 0;
    switch(message){
    case 8:
        if(hit==2){int index=native_gui_backend_MenuHit(window,(int)x,(int)y);if(index>=0)native_gui_backend_TrackMenuBar(window,index);return 0;}
        native_gui_default_input_state[7]=hit;native_gui_default_input_state[8]=hit;native_gui_default_input_state[6]=window;native_gui_input_PressPart(window,hit);return 0;
    case 11:{
        unsigned hover=W(window+200);
        if(hover&&hit==1){native_gui_PostMessage(hover,0x50,0,0);native_gui_PostMessage(W(window+200),11,hit,packed(x,y));W(window+200)=0;}
        unsigned pressed=native_gui_default_input_state[7];
        if(!pressed||(pressed==19&&native_gui_default_input_state[6]==window))return 0;
        unsigned old=native_gui_default_input_state[8];
        if(old==pressed){if(hit!=old){native_gui_input_RestorePart(window,old);native_gui_default_input_state[8]=hit;}}
        else if(hit==native_gui_default_input_state[7]){native_gui_input_PressPart(window,hit);native_gui_default_input_state[8]=hit;}
        return 0;}
    case 9:{
        unsigned pressed=native_gui_default_input_state[7];
        if(pressed!=19&&hit==pressed){
            native_gui_input_RestorePart(window,hit);
            if(hit==21)native_gui_SendNotifyMessage(window,0x66,0,0);
            else if(hit==22)native_gui_SendNotifyMessage(window,0x68,0,0);
            else if(hit==23)native_gui_SendNotifyMessage(window,0x69,0,0);
            else if(hit==20&&W(window+56))native_gui_backend_TrackPopupMenu(W(window+56),0x2000,(int)x,(int)y,window);
        }
        native_gui_default_input_state[7]=0;native_gui_default_input_state[8]=0;native_gui_default_input_state[6]=0;return 0;}
    case 13:if(hit==19&&W(window+56))native_gui_backend_TrackPopupMenu(W(window+56),0x2000,(int)x,(int)y,window);return 0;
    case 10:if(hit==20)native_gui_SendNotifyMessage(window,0x66,0,0);return 0;
    default:return 0;
    }
}

