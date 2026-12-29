/* Text/image layout and disabled two-pass text. No font/raster implementation
 * is substituted for these control algorithms. */
#include "native_button_drawing.h"
#include "native_gui_stock_images.h"
#include "native_button_data.h"
static int half_toward_zero(int value)
{return (int)((u32)value+((u32)value>>31))>>1;}
FN(native_gui_button_DrawContent)
void native_gui_button_DrawContent(u32 control,u32 dc,u32 style,const volatile Rect *content)
{
    unsigned image=style&BBK_STY_BTN_CONTENTMASK;
    if(image==BBK_STY_BTN_TEXT || image==BBK_STY_BTN_LEFTTEXT){
        unsigned flags=native_button_text_flags(style);
        native_gui_SetBkColor(dc,native_gui_GetWindowBkColor(control));
        if(style&BBK_WS_DISABLED){
            Rect old;native_runtime_memcpy((u32)&old,(u32)content,16);native_gui_SetBkMode(dc,1);
            native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(15));native_gui_OffsetRect((void*)content,1,1);
            basic_DrawTextEx(dc,GUI_WINDOW_WORD(control,caption),-1,(u32)content,0,flags);
            native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(7));basic_DrawTextEx(dc,GUI_WINDOW_WORD(control,caption),-1,(u32)&old,0,flags);
        }else{
            native_gui_SetBkMode(dc,1);native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(16));
            basic_DrawTextEx(dc,GUI_WINDOW_WORD(control,caption),-1,(u32)content,0,flags);
        }return;
    }
    if(image==BBK_STY_BTN_ICON || image==BBK_STY_BTN_BITMAP){
        u32 data=GUI_WINDOW_WORD(control,control_state);if(!BUTTON_DATA_WORD(data,image))return;
        int width=add32(sub32(content->right,content->left),1),height=add32(sub32(content->bottom,content->top),1);
        if(image==BBK_STY_BTN_BITMAP)native_gui_FillBoxWithBitmap((int)dc,content->left,content->top,width,height,(T_GUI_Bitmap*)BUTTON_DATA_WORD(data,image));
        else native_gui_DrawIcon(dc,content->left,content->top,width,height,BUTTON_DATA_WORD(data,image));
        return;
    }
    if(image!=BBK_STY_BTN_ICONWITHSTRING || !BUTTON_DATA_WORD(GUI_WINDOW_WORD(control,control_state),image))return;
    Rect r;native_gui_GetClientRect(control,(u32*)&r);unsigned length=native_runtime_strlen(GUI_WINDOW_WORD(control,caption));
    unsigned char_width=(unsigned)native_gui_GetSysCharWidth();int text_width=(int)(length*char_width);
    unsigned lines=text_width>add32(sub32(r.right,r.left),1)?2:1;
    u32 icon=BUTTON_DATA_WORD(GUI_WINDOW_WORD(control,control_state),image);
    int extra_x=sub32(sub32(r.right,r.left),sub32((int)W32(icon,offsetof(NativeIcon,width)),1));
    int char_height=native_gui_GetSysCharHeight();
    int before_icon=sub32(sub32(r.bottom,r.top),sub32((int)(lines*(unsigned)char_height),1));
    int icon_height=(int)W32(icon,offsetof(NativeIcon,height)),extra_y=sub32(before_icon,icon_height);
    /* AE4E consumes the signed SUB flags from the preceding delay slot;
     * compare operands, not a separately re-compared wrapped result. */
    if(extra_x<0 || before_icon<icon_height)return;
    native_gui_DrawIcon(dc,add32(r.left,half_toward_zero(extra_x)),add32(r.top,half_toward_zero(extra_y)),0,0,BUTTON_DATA_WORD(GUI_WINDOW_WORD(control,control_state),image));
    char_height=native_gui_GetSysCharHeight();r.top=sub32(r.bottom,(int)(lines*(unsigned)char_height));
    native_gui_SetBkColor(dc,native_gui_GetWindowBkColor(control));native_gui_SetBkMode(dc,1);native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(16));
    basic_DrawTextEx(dc,GUI_WINDOW_WORD(control,caption),-1,(u32)&r,0,
        BBK_DT_WORDBREAK|BBK_DT_CENTER|BBK_DT_VCENTER);
}
