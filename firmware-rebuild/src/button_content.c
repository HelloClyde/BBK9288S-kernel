/* Text/image layout and disabled two-pass text. No font/raster implementation
 * is substituted for these control algorithms. */
#include "basic_controls_abi.h"
static unsigned text_flags(u32 style)
{
    unsigned flags=(style&0x2000)?0x10:0x20;if((style&15)<=1)return flags|5;
    flags=0;unsigned align=style&0xf00;
    if(align==0x100)flags=0x10;else if(align==0x200)flags=0x12;else if(align==0x300)flags=0x11;
    if(align==0x400)flags=0x20;else if(align==0x800)flags=0x28;else if(align==0xc00)flags=0x24;
    return flags;
}
static int half_toward_zero(int value)
{return (int)((u32)value+((u32)value>>31))>>1;}
FN(native_gui_button_DrawContent)
void native_gui_button_DrawContent(u32 control,u32 dc,u32 style,const volatile Rect *content)
{
    unsigned image=style&0xf0;
    if(image==0 || image==0x20){
        unsigned flags=text_flags(style);native_gui_SetBkColor(dc,native_gui_GetWindowBkColor(control));
        if(style&0x04000000u){
            Rect old;native_runtime_memcpy((u32)&old,(u32)content,16);native_gui_SetBkMode(dc,1);
            native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(15));native_gui_OffsetRect((void*)content,1,1);
            native_gui_backend_BasicDrawTextEx(dc,W32(control,120),-1,(u32)content,0,flags);
            native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(7));native_gui_backend_BasicDrawTextEx(dc,W32(control,120),-1,(u32)&old,0,flags);
        }else{
            native_gui_SetBkMode(dc,1);native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(16));
            native_gui_backend_BasicDrawTextEx(dc,W32(control,120),-1,(u32)content,0,flags);
        }return;
    }
    if(image==0x40 || image==0x80){
        u32 data=W32(control,112);if(!W32(data,4))return;
        int width=add32(sub32(content->right,content->left),1),height=add32(sub32(content->bottom,content->top),1);
        if(image==0x80)native_gui_backend_BasicDrawBitmap((int)dc,content->left,content->top,width,height,(T_GUI_Bitmap*)W32(data,4));
        else native_gui_backend_BasicDrawIcon(dc,content->left,content->top,width,height,W32(data,4));
        return;
    }
    if(image!=0x90 || !W32(W32(control,112),4))return;
    Rect r;native_gui_GetClientRect(control,(u32*)&r);unsigned length=native_runtime_strlen(W32(control,120));
    unsigned char_width=(unsigned)native_gui_backend_BasicFontWidth();int text_width=(int)(length*char_width);
    unsigned lines=text_width>add32(sub32(r.right,r.left),1)?2:1;
    u32 icon=W32(W32(control,112),4);
    int extra_x=sub32(sub32(r.right,r.left),sub32((int)W32(icon,0),1));
    int char_height=native_gui_backend_BasicFontHeight();
    int before_icon=sub32(sub32(r.bottom,r.top),sub32((int)(lines*(unsigned)char_height),1));
    int icon_height=(int)W32(icon,4),extra_y=sub32(before_icon,icon_height);
    /* AE4E consumes the signed SUB flags from the preceding delay slot;
     * compare operands, not a separately re-compared wrapped result. */
    if(extra_x<0 || before_icon<icon_height)return;
    native_gui_backend_BasicDrawIcon(dc,add32(r.left,half_toward_zero(extra_x)),add32(r.top,half_toward_zero(extra_y)),0,0,W32(W32(control,112),4));
    char_height=native_gui_backend_BasicFontHeight();r.top=sub32(r.bottom,(int)(lines*(unsigned)char_height));
    native_gui_SetBkColor(dc,native_gui_GetWindowBkColor(control));native_gui_SetBkMode(dc,1);native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(16));
    native_gui_backend_BasicDrawTextEx(dc,W32(control,120),-1,(u32)&r,0,0x15);
}
