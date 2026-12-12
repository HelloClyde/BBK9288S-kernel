/* SPDX-License-Identifier: Apache-2.0
 * Isolated C draft, original 9288S geometry / hit-test family.
 */
#include "native_subsystems.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define W(a) (*(volatile unsigned*)(a))
#define B(a) (*(volatile unsigned char*)(a))
#define H(a) (*(volatile unsigned short*)(a))
#define S(x) ((int)(x))
extern unsigned native_runtime_memcpy(unsigned,unsigned,unsigned);
extern int native_gui_backend_GetMetric(int);
#include "native_gui_rectangles.h"
#include "native_runtime_soft.h"

FN(native_gui_geometry_ChildAt)
unsigned native_gui_geometry_ChildAt(unsigned window,int x,int y,unsigned output)
{
    unsigned c=W(window+204),hit;
    if(c) {
        if(W(c+204)){if(output)W(output)=12;return c;}
        hit=(unsigned)native_gui_SendMessage(c,0x21,(unsigned)x,(unsigned)y);
        if(hit!=1&&hit!=3){if(output)W(output)=hit;return c;}
    }
    for(c=W(window+192);c;c=W(c+208)) {
        if((W(c+36)&0x08000000)&&native_gui_PtInRect((const volatile native_gui_rectangle *)(c+4),x,y)) {
            hit=(unsigned)native_gui_SendMessage(c,0x21,(unsigned)x,(unsigned)y);
            if(hit!=1&&hit!=3){if(output)W(output)=hit;return c;}
        }
    }
    return 0;
}
FN(native_gui_geometry_Border)
unsigned native_gui_geometry_Border(unsigned window)
{
    if(W(window+36)&0x00400000)return (unsigned)native_gui_backend_GetMetric(2);
    if(W(window+36)&0x00200000)return (unsigned)native_gui_backend_GetMetric(3);
    if(W(window+36)&0x00100000)return (unsigned)native_gui_backend_GetMetric(4);
    return 0;
}
FN(native_gui_geometry_VScrollRect)
unsigned native_gui_geometry_VScrollRect(unsigned window,unsigned out)
{
    if(!(W(window+36)&0x00080000))return 0;
    unsigned border=native_gui_geometry_Border(window),m=(unsigned)native_gui_backend_GetMetric(25);
    W(out)=W(window+12)-m-border+1;W(out+8)=W(window+12)-border;
    W(out+4)=W(window+24);W(out+12)=W(window+16)-border;
    if((W(window+36)&0x00040000)&&!(B(window+180)&2))W(out+12)-=(unsigned)native_gui_backend_GetMetric(28);
    return 1;
}
FN(native_gui_geometry_HScrollRect)
unsigned native_gui_geometry_HScrollRect(unsigned window,unsigned out)
{
    if(!(W(window+36)&0x00040000))return 0;
    unsigned border=native_gui_geometry_Border(window),m=(unsigned)native_gui_backend_GetMetric(28);
    W(out+4)=W(window+16)-m-border+1;W(out+12)=W(window+16)-border;
    W(out)=W(window+20);W(out+8)=W(window+12)-border;
    if((W(window+36)&0x00080000)&&!(B(window+152)&2))W(out+8)-=(unsigned)native_gui_backend_GetMetric(25);
    return 1;
}
FN(native_gui_geometry_HScrollHit)
unsigned native_gui_geometry_HScrollHit(unsigned window,int x,int y)
{
    unsigned r[4],part[4];
    if((B(window+180)&3))return 0x80;
    if(!native_gui_geometry_HScrollRect(window,(unsigned)r))return 0x80;
    if(!native_gui_PtInRect((const volatile native_gui_rectangle *)(r),x,y))return 0x80;
    part[1]=r[1];part[3]=r[3];part[0]=r[0];part[2]=r[0]+(unsigned)native_gui_backend_GetMetric(27);
    if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 0x81;
    part[0]=r[2]-(unsigned)native_gui_backend_GetMetric(27);part[2]=r[2];
    if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 0x82;
    unsigned p=r[0]+W(window+172)+(unsigned)native_gui_backend_GetMetric(27);
    if(x<S(p))return 0x83;
    p=r[0]+W(window+172)+W(window+176)+(unsigned)native_gui_backend_GetMetric(27);
    return x>S(p)?0x84:0x89;
}
FN(native_gui_geometry_VScrollHit)
unsigned native_gui_geometry_VScrollHit(unsigned window,int x,int y)
{
    unsigned r[4],part[4];
    if(B(window+152)&3)return 0x80;
    if(!native_gui_geometry_VScrollRect(window,(unsigned)r))return 0x80;
    if(!native_gui_PtInRect((const volatile native_gui_rectangle *)(r),x,y))return 0x80;
    part[0]=r[0];part[2]=r[2];part[1]=r[1];part[3]=r[1]+(unsigned)native_gui_backend_GetMetric(26);
    if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 0x85;
    part[1]=r[3]-(unsigned)native_gui_backend_GetMetric(26);part[3]=r[3];
    if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 0x86;
    unsigned p=r[1]+W(window+144)+(unsigned)native_gui_backend_GetMetric(26);
    if(y<S(p))return 0x87;
    p=r[1]+W(window+144)+W(window+148)+(unsigned)native_gui_backend_GetMetric(26);
    return y>S(p)?0x88:0x89;
}
FN(native_gui_geometry_ScrollPartGeometry)
unsigned native_gui_geometry_ScrollPartGeometry(unsigned window,int hit,unsigned x,unsigned y,unsigned width,unsigned height)
{
    unsigned r[4];
    /* An obsolete/nonexistent scrollbar hit has no rectangle. The factory
     * code ignored this failure and read uninitialized stack coordinates.
     * Reject it before writing outputs or requesting metrics. */
    if(hit<=0x84) {if(!native_gui_geometry_HScrollRect(window,(unsigned)r))return 0;}
    else if(!native_gui_geometry_VScrollRect(window,(unsigned)r))return 0;
    W(width)=(unsigned)native_gui_backend_GetMetric(27);W(height)=(unsigned)native_gui_backend_GetMetric(28);
    switch(hit){
    case 0x82:W(x)=r[2]-(unsigned)native_gui_backend_GetMetric(27)+1;W(y)=r[1];break;
    case 0x81:case 0x85:W(x)=r[0];W(y)=r[1];break;
    case 0x86:W(x)=r[0];W(y)=r[3]-(unsigned)native_gui_backend_GetMetric(26)+1;break;
    default:return 0;
    }
    W(x)-=W(window+4);W(y)-=W(window+8);return 1;
}
FN(native_gui_geometry_CaptionPartGeometry)
unsigned native_gui_geometry_CaptionPartGeometry(unsigned window,unsigned hit,unsigned x,unsigned y,unsigned width,unsigned height)
{
    if(hit&0x80)return native_gui_geometry_ScrollPartGeometry(window,(int)hit,x,y,width,height);
    unsigned border=native_gui_geometry_Border(window),icon=0;
    if(!(W(window+36)&0x20000000))return 0;
    if(W(window+52)){native_gui_backend_GetMetric(6);icon=(unsigned)native_gui_backend_GetMetric(7);}
    unsigned caption=(unsigned)native_gui_backend_GetMetric(5);
    unsigned right=W(window+12)-W(window+4)-border;
    W(x)=right-(unsigned)native_gui_backend_GetMetric(23);
    W(y)=(unsigned)native_gui_backend_GetMetric(22);
    W(width)=(unsigned)native_gui_backend_GetMetric(23);
    unsigned sy=W(y);
    unsigned gap=caption-sy;
    if(S(sy)<S(caption)) {W(y)=border+(unsigned)(S(gap)>>1);W(height)=(unsigned)native_gui_backend_GetMetric(22);}
    else {W(y)=border;W(height)=icon;}
    if(!(W(window+40)&0x20000000)) {
        if(hit==0x15)return 1;
        W(x)-=(unsigned)native_gui_backend_GetMetric(23);
        W(x)-=(unsigned)native_gui_backend_GetMetric(24)*2;
    }
    if(W(window+36)&0x10000) {
        if(hit==0x16)return 1;
        W(x)-=(unsigned)native_gui_backend_GetMetric(23);
        W(x)-=(unsigned)native_gui_backend_GetMetric(24);
    }
    if(W(window+36)&0x20000)return hit==0x17;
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
    unsigned scroll=window+128+(horizontal?28:0);
    if(W(scroll)==W(scroll+4)) {
        B(scroll+24)|=2;native_gui_SendMessage(window,0x22,0,0);return;
    }
    unsigned arrow=(unsigned)native_gui_backend_GetMetric(horizontal?27:26);
    unsigned span=(horizontal?W(rect+8)-W(rect):W(rect+12)-W(rect+4))-(arrow*2-1);
    if(!W(scroll+12)) {
        W(scroll+20)=(unsigned)native_gui_backend_GetMetric(30);
        if(S(W(scroll+20))>S(span))W(scroll+20)=(unsigned)native_gui_backend_GetMetric(29);
    } else {
        W(scroll+20)=rounded_ratio(span*W(scroll+12),W(scroll+4)-W(scroll));
        unsigned minimum=(unsigned)native_gui_backend_GetMetric(29)-3;
        if(S(W(scroll+20))<S(minimum))W(scroll+20)=(unsigned)native_gui_backend_GetMetric(29)-3;
    }
    W(scroll+16)=rounded_ratio(span*(W(scroll+8)-W(scroll)),W(scroll+4)-W(scroll));
    unsigned len=W(scroll+20);
    if(S(W(scroll+16)+len)>S(span))W(scroll+16)=span-len;
    if(S(W(scroll+16))<0)W(scroll+16)=0;
}
FN(native_gui_geometry_UpdateClient)
void native_gui_geometry_UpdateClient(unsigned window,unsigned proposed,unsigned output)
{
    unsigned border=native_gui_geometry_Border(window),caption=0,menu=0;
    if(W(window+36)&0x20000000) {
        caption=(unsigned)native_gui_backend_GetMetric(5);
        if(H(window+2)==0x11&&W(window+52)){native_gui_backend_GetMetric(6);native_gui_backend_GetMetric(7);}
    }
    if(H(window+2)==0x11&&W(window+48))menu=(unsigned)native_gui_backend_GetMetric(8)+(unsigned)native_gui_backend_GetMetric(10)*2;
    if(proposed) {
        native_runtime_memcpy(window+4,proposed,16);
        unsigned minwidth=0,minheight=menu+caption*2;
        if(W(window+36)&0x80000) {minwidth=(unsigned)native_gui_backend_GetMetric(25);unsigned m=(unsigned)native_gui_backend_GetMetric(26);minheight+=(m+(unsigned)native_gui_backend_GetMetric(29))*2;}
        if(H(window+2)==0x11)minwidth+=(unsigned)native_gui_backend_GetMetric(0);
        if(W(window+36)&0x40000) {minheight+=(unsigned)native_gui_backend_GetMetric(28);unsigned m=(unsigned)native_gui_backend_GetMetric(27);minwidth+=(m+(unsigned)native_gui_backend_GetMetric(29))*2;}
        if(S(minheight)>S(W(window+16)-W(window+8)))W(window+16)=minheight+W(window+8);
        unsigned right=minwidth+W(window+4);
        if(S(W(window+12))<S(right))W(window+12)=right;
        if(output)native_runtime_memcpy(output,window+4,16);
    }
    native_runtime_memcpy(window+20,window+4,16);
    W(window+20)+=border;unsigned top=W(window+24)+border;
    W(window+28)-=border;W(window+32)-=border;
    W(window+24)=top+caption+menu;
    unsigned r[4];
    if((W(window+36)&0x40000)&&!(B(window+180)&2)) {
        native_gui_geometry_HScrollRect(window,(unsigned)r);native_gui_geometry_UpdateThumb(window,1,(unsigned)r);
        W(window+32)-=(unsigned)native_gui_backend_GetMetric(28);
    }
    if((W(window+36)&0x80000)&&!(B(window+152)&2)) {
        native_gui_geometry_VScrollRect(window,(unsigned)r);native_gui_geometry_UpdateThumb(window,0,(unsigned)r);
        W(window+28)-=(unsigned)native_gui_backend_GetMetric(25);
    }
}
FN(native_gui_geometry_CopyOuter)
unsigned native_gui_geometry_CopyOuter(unsigned window,unsigned output){return native_runtime_memcpy(output,window+4,16);}
FN(native_gui_geometry_CopyClient)
unsigned native_gui_geometry_CopyClient(unsigned window,unsigned output){return native_runtime_memcpy(output,window+20,16);}
static unsigned style_border(unsigned style)
{
    if(style&0x400000)return(unsigned)native_gui_backend_GetMetric(2);
    if(style&0x200000)return(unsigned)native_gui_backend_GetMetric(3);
    if(style&0x100000)return(unsigned)native_gui_backend_GetMetric(4);
    return 0;
}
FN(native_gui_geometry_OuterWidth)
unsigned native_gui_geometry_OuterWidth(unsigned style,unsigned width)
{
    unsigned border=style_border(style),scroll=0;
    if(style&0x80000)scroll=(unsigned)native_gui_backend_GetMetric(25);
    return width+border*2+scroll;
}
FN(native_gui_geometry_OuterHeight)
unsigned native_gui_geometry_OuterHeight(unsigned style,unsigned height,unsigned hasmenu)
{
    unsigned border=style_border(style),scroll=0,caption=0,menu=0;
    if(style&0x40000)scroll=(unsigned)native_gui_backend_GetMetric(28);
    if(style&0x20000000)caption=(unsigned)native_gui_backend_GetMetric(5);
    if(hasmenu)menu=(unsigned)native_gui_backend_GetMetric(8)+(unsigned)native_gui_backend_GetMetric(10)*2;
    return height+border*2+caption+scroll+menu;
}
FN(native_gui_geometry_NonClientHit)
unsigned native_gui_geometry_NonClientHit(unsigned window,int x,int y)
{
    unsigned border=native_gui_geometry_Border(window),r[4],cap[4],part[4];
    if((W(window+36)&0x40000)&&!(B(window+180)&2)) {native_gui_geometry_HScrollRect(window,(unsigned)r);if(native_gui_PtInRect((const volatile native_gui_rectangle *)(r),x,y))return 24;}
    if((W(window+36)&0x80000)&&!(B(window+152)&2)) {native_gui_geometry_VScrollRect(window,(unsigned)r);if(native_gui_PtInRect((const volatile native_gui_rectangle *)(r),x,y))return 25;}
    if(W(window+36)&0x20000000) {
        unsigned caption=(unsigned)native_gui_backend_GetMetric(5),iconx=0,icony=0;
        if(H(window+2)==0x11&&W(window+52)){iconx=(unsigned)native_gui_backend_GetMetric(6);icony=(unsigned)native_gui_backend_GetMetric(7);}
        cap[0]=W(window+4)+border;cap[1]=W(window+8)+border;cap[2]=W(window+12)-border;cap[3]=cap[1]+caption;
        if(H(window+2)==0x11&&W(window+52)) {part[0]=cap[0];part[1]=cap[1];part[2]=cap[0]+iconx;part[3]=cap[1]+icony;if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 20;}
        unsigned m=(unsigned)native_gui_backend_GetMetric(23);part[0]=cap[2]-m;part[1]=cap[1];part[2]=cap[2];part[3]=cap[1]+(unsigned)native_gui_backend_GetMetric(22);
        if(!(W(window+40)&0x20000000)) {if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 21;part[0]-=(unsigned)native_gui_backend_GetMetric(23);part[0]-=(unsigned)native_gui_backend_GetMetric(24)*2;}
        if(W(window+36)&0x10000) {part[2]=part[0]+(unsigned)native_gui_backend_GetMetric(23);if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 22;part[0]-=(unsigned)native_gui_backend_GetMetric(23);part[0]-=(unsigned)native_gui_backend_GetMetric(24);}
        if(W(window+36)&0x20000) {part[2]=part[0]+(unsigned)native_gui_backend_GetMetric(23);if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 23;}
        if(H(window+2)==0x11&&W(window+48)) {part[0]=cap[0];part[1]=cap[3]+1;part[2]=cap[2];part[3]=part[1]+(unsigned)native_gui_backend_GetMetric(8);part[3]+=(unsigned)native_gui_backend_GetMetric(10)*2;if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 2;}
        return native_gui_PtInRect((const volatile native_gui_rectangle *)(cap),x,y)?19:17;
    }
    cap[0]=W(window+4)+border;cap[1]=W(window+8)+border;cap[2]=W(window+12)-border;cap[3]=cap[1];
    if(H(window+2)==0x11&&W(window+48)) {part[0]=cap[0];part[1]=cap[3]+1;part[2]=cap[2];part[3]=part[1]+(unsigned)native_gui_backend_GetMetric(8);part[3]+=(unsigned)native_gui_backend_GetMetric(10)*2;if(native_gui_PtInRect((const volatile native_gui_rectangle *)(part),x,y))return 2;}
    return 17;
}
FN(native_gui_default_20_5f)
unsigned native_gui_default_20_5f(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    switch(message) {
    case 0x21:if(native_gui_PtInRect((const volatile native_gui_rectangle *)(window+20),(int)wp,(int)lp))return 12;return native_gui_geometry_NonClientHit(window,(int)wp,(int)lp);
    case 0x22:native_gui_geometry_UpdateClient(window,wp,lp);return 0;
    case 0x23:native_gui_geometry_CopyOuter(window,lp);return 0;
    case 0x24:native_gui_geometry_CopyClient(window,lp);return 0;
    case 0x25:native_runtime_memcpy(lp,wp,16);return 0;
    case 0x30:case 0x31:{unsigned child=W(window+196);if(child)native_gui_SendMessage(child,message,wp,lp);return 0;}
    case 0x32:
        if(H(window+2)!=0x12||(W(window+36)&0x4000000))return 0;
        {unsigned parent=W(window+188),old=W(parent+196);
        if(old==window)return 0;
        if(old){native_gui_SendMessage(old,0x33,0,0);old=W(W(window+188)+196);native_gui_SendMessage(old,0x31,0,0);}
        W(W(window+188)+196)=window;native_gui_SendMessage(window,0x33,1,0);native_gui_SendMessage(window,0x30,0,1);return 0;}
    default:return 0;
    }
}
