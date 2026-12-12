/* All outputs are volatile to retain the original alias write/read order. */
#include "basic_controls_abi.h"
void native_gui_SetRect(volatile Rect*,int,int,int,int);
FN(native_gui_button_CalcRects)
void native_gui_button_CalcRects(u32 window,u32 style,volatile Rect *bounds,volatile Rect *content,volatile Rect *mark)
{
    native_gui_GetClientRect(window,(u32*)bounds);bounds->right=sub32(bounds->right,1);bounds->bottom=sub32(bounds->bottom,1);
    unsigned image=style&0xf0;
    if(image==0x40 || image==0x80)native_gui_SetRect(content,bounds->left,bounds->top,bounds->right,bounds->bottom);
    else native_gui_SetRect(content,add32(bounds->left,4),add32(bounds->top,4),sub32(bounds->right,4),sub32(bounds->bottom,4));
    native_gui_SetRectEmpty(mark);
    if((style&15)<=1 || (style&0x1000))return;
    if(style&0x20){
        native_gui_SetRect(content,add32(bounds->left,1),add32(bounds->top,1),sub32(bounds->right,16),sub32(bounds->bottom,1));
        native_gui_SetRect(mark,sub32(bounds->right,14),add32(bounds->top,1),sub32(bounds->right,1),sub32(bounds->bottom,1));
    }else{
        native_gui_SetRect(content,add32(bounds->left,16),add32(bounds->top,1),sub32(bounds->right,1),sub32(bounds->bottom,1));
        native_gui_SetRect(mark,add32(bounds->left,1),add32(bounds->top,1),add32(bounds->left,14),sub32(bounds->bottom,1));
    }
}
FN(native_gui_button_CalcTextRect)
void native_gui_button_CalcTextRect(u32 control,u32 dc,u32 style,const volatile Rect *content,volatile Rect *result)
{
    bytes_copy(result,content,16);unsigned flags=(style&0x2000)?0x10:0x20;
    if((style&15)<=1)flags|=5;
    else{
        flags=0;unsigned align=style&0xf00;
        if(align==0x100)flags=0x10;else if(align==0x200)flags=0x12;else if(align==0x300)flags=0x11;
        if(align==0x400)flags=0x20;else if(align==0x800)flags=0x28;else if(align==0xc00)flags=0x24;
    }
    native_gui_backend_BasicDrawTextEx(dc,W32(control,120),-1,(u32)result,0,flags|0x400);
}
