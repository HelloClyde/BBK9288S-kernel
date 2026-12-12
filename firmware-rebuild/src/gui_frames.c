/* SPDX-License-Identifier: Apache-2.0 - native palette frame geometry. */
#include "paint_abi.h"
#include "native_gui_frames.h"
#include "native_gui_fillbox.h"
unsigned native_gui_GetWindowElementColor(unsigned);
unsigned native_gui_SetPenColor(unsigned,unsigned);
unsigned native_gui_SetBrushColor(unsigned,unsigned);
static void pen(int dc,unsigned element){native_gui_SetPenColor((unsigned)dc,native_gui_GetWindowElementColor(element));}
static void fill(int dc,int color,int l,int t,int w,int h)
{if(color>0){native_gui_SetBrushColor((unsigned)dc,(unsigned)color);native_gui_FillBox(dc,l,t,w,h);}}
static void corner(int dc,int ax,int ay,int bx,int by,int cx,int cy)
{native_gui_MoveTo(dc,ax,ay);native_gui_LineTo(dc,bx,by);native_gui_LineTo(dc,cx,cy);}
FN(native_gui_Draw3DUpFrame)
void native_gui_Draw3DUpFrame(int dc,int l,int t,int r,int b,int color)
{
    pen(dc,26);native_gui_Rectangle(dc,l,t,r,b);
    pen(dc,22);native_gui_Rectangle(dc,l,t,sub32(r,1),sub32(b,1));
    pen(dc,21);corner(dc,l,b,r,b,r,t);
    pen(dc,25);corner(dc,add32(l,1),sub32(b,1),add32(l,1),add32(t,1),sub32(r,1),add32(t,1));
    fill(dc,color,add32(l,2),add32(t,2),sub32(sub32(r,l),3),sub32(sub32(b,t),3));
}
FN(native_gui_Draw3DDownFrame)
void native_gui_Draw3DDownFrame(int dc,int l,int t,int r,int b,int color)
{
    pen(dc,21);corner(dc,l,b,l,t,r,t);
    pen(dc,22);corner(dc,add32(l,1),sub32(b,1),add32(l,1),add32(t,1),sub32(r,1),add32(t,1));
    pen(dc,26);corner(dc,add32(l,1),sub32(b,1),sub32(r,1),sub32(b,1),sub32(r,1),add32(t,1));
    pen(dc,25);corner(dc,l,b,r,b,r,t);
    fill(dc,color,add32(l,2),add32(t,2),sub32(sub32(r,l),3),sub32(sub32(b,t),3));
}
FN(native_gui_Draw3DUpThinFrame)
void native_gui_Draw3DUpThinFrame(int dc,int l,int t,int r,int b,int color)
{
    pen(dc,31);corner(dc,l,b,r,b,r,t);pen(dc,29);corner(dc,l,b,l,t,r,t);
    fill(dc,color,add32(l,1),add32(t,1),sub32(sub32(r,l),2),sub32(sub32(b,t),2));
}
FN(native_gui_Draw3DDownThinFrame)
void native_gui_Draw3DDownThinFrame(int dc,int l,int t,int r,int b,int color)
{
    pen(dc,29);corner(dc,l,b,r,b,r,t);pen(dc,31);corner(dc,l,b,l,t,r,t);
    fill(dc,color,add32(l,1),add32(t,1),sub32(sub32(r,l),2),sub32(sub32(b,t),2));
}
FN(native_gui_Draw3DBorder)
void native_gui_Draw3DBorder(int dc,int l,int t,int r,int b)
{
    pen(dc,29);native_gui_Rectangle(dc,add32(l,1),add32(t,1),sub32(r,1),sub32(b,1));
    pen(dc,31);native_gui_Rectangle(dc,l,t,sub32(r,2),sub32(b,2));
}
FN(native_gui_Draw3DControlFrame)
void native_gui_Draw3DControlFrame(int dc,int x0,int y0,int x1,int y1,int color,unsigned up)
{
    int l=x0<x1?x0:x1,t=y0<y1?y0:y1,r=x0>x1?x0:x1,b=y0>y1?y0:y1;
    volatile DC *context=screen_if_zero((volatile DC*)(unsigned)dc);
    int depth=native_gui_gal_output->bits_fn((struct T_GAL_GraphicContext*)context->gc);
    if(up){
        pen(dc,25);
        if(depth==1)corner(dc,add32(l,1),b,add32(l,1),add32(t,1),r,add32(t,1));
        else corner(dc,l,b,l,t,r,t);
        pen(dc,21);corner(dc,r,t,r,b,l,b);
        l=add32(l,1);t=add32(t,1);r=sub32(r,1);b=sub32(b,1);
        pen(dc,22);
        if(depth==1)corner(dc,sub32(l,1),b,sub32(l,1),sub32(t,1),r,sub32(t,1));
        else corner(dc,l,b,l,t,r,t);
        pen(dc,22);native_gui_LineTo(dc,r,b);native_gui_LineTo(dc,l,b);
    }else{
        pen(dc,22);corner(dc,l,b,l,t,r,t);pen(dc,25);corner(dc,l,b,r,b,r,t);
        l=add32(l,1);t=add32(t,1);r=sub32(r,1);b=sub32(b,1);
        pen(dc,21);corner(dc,l,b,l,t,r,t);pen(dc,22);corner(dc,l,b,r,b,r,t);
    }
    fill(dc,color,add32(l,1),add32(t,1),sub32(sub32(r,l),1),sub32(sub32(b,t),1));
}
FN(native_gui_DrawFlatControlFrameEx)
void native_gui_DrawFlatControlFrameEx(int dc,int x0,int y0,int x1,int y1,int color,int radius,int up)
{
    int l=x0<x1?x0:x1,t=y0<y1?y0:y1,r=x0>x1?x0:x1,b=y0>y1?y0:y1;
    fill(dc,color,l,t,add32(sub32(r,l),1),add32(sub32(b,t),1));
    pen(dc,35); /* EXT(0) + low immediate35: not signed -29. */
    if(radius<=0)native_gui_Rectangle(dc,l,t,r,b);
    if(up==1){r=sub32(r,1);b=sub32(b,1);}
    native_gui_MoveTo(dc,add32(l,radius),t);native_gui_LineTo(dc,sub32(r,radius),t);
    native_gui_LineTo(dc,r,add32(t,radius));native_gui_LineTo(dc,r,sub32(b,radius));
    native_gui_LineTo(dc,sub32(r,radius),b);native_gui_LineTo(dc,add32(l,radius),b);
    native_gui_LineTo(dc,l,sub32(b,radius));native_gui_LineTo(dc,l,add32(t,radius));native_gui_LineTo(dc,add32(l,radius),t);
    radius=add32(radius,1);
    if(up==1){
        native_gui_MoveTo(dc,add32(r,1),add32(t,radius));native_gui_LineTo(dc,add32(r,1),sub32(b,radius));
        native_gui_MoveTo(dc,add32(l,radius),add32(b,1));native_gui_LineTo(dc,add32(sub32(r,radius),1),add32(b,1));
    }else if(up==0){
        native_gui_MoveTo(dc,add32(l,radius),add32(t,1));native_gui_LineTo(dc,sub32(r,radius),add32(t,1));
        native_gui_MoveTo(dc,add32(l,1),add32(t,radius));native_gui_LineTo(dc,add32(l,1),sub32(b,radius));
    }
}
