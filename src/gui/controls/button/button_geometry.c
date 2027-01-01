/* All outputs are volatile to retain the original alias write/read order. */
#include "native_button_drawing.h"
#include "native_window_fields.h"
#include "basic_controls_abi.h"
void native_gui_SetRect(volatile Rect*,int,int,int,int);
FN(native_gui_button_CalcRects)
void native_gui_button_CalcRects(u32 window,u32 style,volatile Rect *bounds,volatile Rect *content,volatile Rect *mark)
{
    native_gui_GetClientRect(window,(u32*)bounds);bounds->right=sub32(bounds->right,1);bounds->bottom=sub32(bounds->bottom,1);
    unsigned image=style&BBK_STY_BTN_CONTENTMASK;
    if(image==BBK_STY_BTN_ICON || image==BBK_STY_BTN_BITMAP)native_gui_SetRect(content,bounds->left,bounds->top,bounds->right,bounds->bottom);
    else native_gui_SetRect(content,add32(bounds->left,4),add32(bounds->top,4),sub32(bounds->right,4),sub32(bounds->bottom,4));
    native_gui_SetRectEmpty(mark);
    if((style&BBK_STY_BTN_TYPEMASK)<=BBK_STY_BTN_DEFPUSHBUTTON || (style&BBK_STY_BTN_PUSHLIKE))return;
    if(style&BBK_STY_BTN_LEFTTEXT){
        native_gui_SetRect(content,add32(bounds->left,1),add32(bounds->top,1),sub32(bounds->right,16),sub32(bounds->bottom,1));
        native_gui_SetRect(mark,sub32(bounds->right,BUTTON_MARK_WIDTH),add32(bounds->top,1),sub32(bounds->right,1),sub32(bounds->bottom,1));
    }else{
        native_gui_SetRect(content,add32(bounds->left,16),add32(bounds->top,1),sub32(bounds->right,1),sub32(bounds->bottom,1));
        native_gui_SetRect(mark,add32(bounds->left,1),add32(bounds->top,1),add32(bounds->left,BUTTON_MARK_WIDTH),sub32(bounds->bottom,1));
    }
}
FN(native_gui_button_CalcTextRect)
void native_gui_button_CalcTextRect(u32 control,u32 dc,u32 style,const volatile Rect *content,volatile Rect *result)
{
    bytes_copy(result,content,sizeof(Rect));
    unsigned flags=native_button_text_flags(style);
    basic_DrawTextEx(dc,GUI_WINDOW_WORD(control,caption),-1,(u32)result,0,flags|BBK_DT_CALCRECT);
}
