/* Button frame/check atlas selection and focus policy; final primitives typed. */
#include "basic_controls_abi.h"
static void frame(u32 dc,const volatile Rect *r,u32 color,unsigned up)
{native_gui_backend_Basic3DFrame(dc,r->left,r->top,r->right,r->bottom,(int)color,up);}
static void glyph(u32 dc,const volatile Rect *mark,int x,int y)
{native_gui_backend_BasicPutSubImage(dc,mark->left,mark->top,14,13,(u32)native_gui_button_state_bitmap,x,y);}
FN(native_gui_button_DrawFrame)
void native_gui_button_DrawFrame(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&15;
    if(type==1){native_gui_SetPenColor(dc,native_gui_GetSysPixelIndex(16));native_gui_backend_BasicRectangle(dc,bounds->left,bounds->top,bounds->right,bounds->bottom);}
    if(type<=1){frame(dc,bounds,native_gui_GetWindowBkColor(control),1);return;}
    if(type==2 || type==3 || type==4 || type==5 || type==6 || type==9){
        if(style&0x1000){frame(dc,bounds,native_gui_GetWindowBkColor(control),1);return;}
        glyph(dc,mark,(style&0x04000000u)?28:0,(type==4 || type==9)?13:0);
    }
}
FN(native_gui_button_DrawCheck)
void native_gui_button_DrawCheck(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&15;
    if(type!=2 && type!=3 && type!=4 && type!=5 && type!=6 && type!=9)return;
    if(style&0x1000){frame(dc,bounds,native_gui_GetSysPixelIndex(7),0);return;}
    glyph(dc,mark,(style&0x04000000u)?56:14,(type==4 || type==9)?13:0);
}
FN(native_gui_button_DrawThreeState)
void native_gui_button_DrawThreeState(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&15;if((type==5 || type==6)&&!(style&0x1000))glyph(dc,mark,28,0);
}
FN(native_gui_button_DrawPressed)
void native_gui_button_DrawPressed(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&15;
    if(type<=1){frame(dc,bounds,native_gui_GetWindowBkColor(control),0);native_gui_OffsetRect((void*)content,1,1);return;}
    if(type!=2 && type!=3 && type!=4 && type!=5 && type!=6 && type!=9)return;
    if(style&0x1000){frame(dc,bounds,native_gui_GetSysPixelIndex(7),0);native_gui_OffsetRect((void*)content,1,1);return;}
    glyph(dc,mark,(W32(W32(control,112),0)&1)?42:28,(type==4 || type==9)?13:0);
}
FN(native_gui_button_DrawFocus)
void native_gui_button_DrawFocus(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&15;
    if(type<=1 || ((type==2 || type==3 || type==5 || type==6)&&(style&0x1000))){
        native_gui_backend_BasicFocusRect(dc,add32(bounds->left,4),add32(bounds->top,4),sub32(bounds->right,4),sub32(bounds->bottom,4));return;
    }
    if(type==2 || type==3 || type==5 || type==6){
        Rect text;native_gui_button_CalcTextRect(control,dc,style,content,&text);
        native_gui_backend_BasicFocusRect(dc,sub32(text.left,1),sub32(text.top,1),add32(text.right,1),add32(text.bottom,1));return;
    }
    if(type==11)native_gui_button_InvertBox(dc,bounds->left,bounds->top,add32(sub32(bounds->right,bounds->left),1),add32(sub32(bounds->bottom,bounds->top),1));
}
