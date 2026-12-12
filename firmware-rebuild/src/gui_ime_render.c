/* SPDX-License-Identifier: Apache-2.0 - IME keyboard and page-button paint. */
#include "native_gui_ime.h"
#include "native_gui_image_area.h"
#include "native_gui_frames.h"
#include "basic_controls_abi.h"
#include "native_recovered_calls.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define RW(a) (*(volatile unsigned*)(a))
#define RI(a) (*(volatile int*)(a))
#define RB(a) (*(volatile unsigned char*)(a))
static void image(int dc,int x,int y,int width,int height,unsigned asset)
{native_gui_PutImageArea(dc,x,y,width,height,(unsigned char*)asset);}
static void crop(int dc,int x,int y,int width,int height,unsigned asset,int sx,int sy)
{native_gui_PutSubImageArea(dc,x,y,width,height,(unsigned char*)asset,sx,sy);}
static void header_lines(int dc)
{
    native_gui_MoveTo((unsigned)dc,0,0);native_gui_LineTo((unsigned)dc,159,0);
    native_gui_MoveTo((unsigned)dc,0,15);native_gui_LineTo((unsigned)dc,159,15);
}
FN(native_gui_ime_DrawKeyboard)
int native_gui_ime_DrawKeyboard(int dc)
{
    switch(RW(0x22a4264u)){
    case 0:image(dc,0,0,160,48,0x218f8e0u);break;
    case 1:
        if(RB(0x22a4280u)==1)image(dc,0,0,160,48,0x218f8e0u);
        else if(RB(0x22a4280u)==0)image(dc,0,0,160,48,0x218f150u);
        break;
    case 2:case 4:case 8:
        header_lines(dc);image(dc,0,0,16,16,0x2191f00u);
        image(dc,144,0,16,16,0x2191eb0u);
        image(dc,0,32,160,48,RW(0x22a4264u)==8?0x2190f90u:0x218f8e0u);break;
    case 16:image(dc,0,0,160,48,0x2191720u);break;
    case 32:image(dc,0,0,160,48,RB(0x22a4273u)==1?0x2190800u:0x2190070u);break;
    case 64:{
        image(dc,0,0,0,0,0x2194df0u);
        int x=RI(0x21cd5b4u),y=RI(0x21cd5b8u)+RB(0x22a4210u)*14+1;
        crop(dc,x,y,24,13,0x21956c0u,x,y);break;
    }
    case 128:{
        image(dc,0,0,0,0,0x2195f90u);
        int x=RI(0x21cd584u)+(RB(0x22a4210u)+1)*20+1,y=RI(0x21cd588u);
        crop(dc,x,y,19,13,0x2196540u,x,y);break;
    }
    default:return 0;
    }
    return 1;
}
FN(native_gui_ime_PaintPage)
void native_gui_ime_PaintPage(unsigned window)
{
    volatile DC *context=native_gui_BeginPaint(window);int dc=(int)context;
    unsigned mode=RW(0x22a4264u),page=RB(0x22a426cu),count=RB(0x22a426du);
    if(mode==2||mode==4||mode==8){
        image(dc,0,0,0,0,page?0x2191f00u:0x2194d50u);
        image(dc,144,0,0,0,(page+1)*10u<count?0x2191eb0u:0x2194da0u);
    }else if(mode==64){
        int x=RI(0x21cd5b4u),y=RI(0x21cd5b8u)+43;
        if(!page)image(dc,x,y,0,0,0x2196b98u);
        else crop(dc,x,y,24,13,0x2194df0u,x,y);
        x=RI(0x21cd5c4u);y=RI(0x21cd5c8u)+43;
        if((page+1)*9u>=count)image(dc,x,y,0,0,0x2196bf8u);
        else crop(dc,x,y,24,13,0x2194df0u,x,y);
        x=RI(0x21cd5b4u);y=RI(0x21cd5b8u);
        if(!(RW(0x22a420cu)&2u))image(dc,x,y+15,24,13,0x2196db4u);
        if(!(RW(0x22a420cu)&4u))image(dc,x,y+29,24,13,0x2196e14u);
    }else if(mode==128){
        int x=RI(0x21cd584u)+1,y=RI(0x21cd588u);
        if(!page)image(dc,x,y,0,0,0x2196b44u);
        else crop(dc,x,y,19,13,0x2195f90u,x,y);
        x=RI(0x21cd584u)+141;
        if((page+1)*10u>=count)image(dc,x,y,0,0,0x2196af0u);
        else crop(dc,x,y,19,13,0x2195f90u,x,y);
        x=RI(0x21cd584u);
        if(!(RW(0x22a420cu)&2u))image(dc,x+41,y,19,13,0x2196cacu);
        if(!(RW(0x22a420cu)&4u))image(dc,x+61,y,19,13,0x2196d00u);
    }
    native_gui_EndPaint(window,context);
}
