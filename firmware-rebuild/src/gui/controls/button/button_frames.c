/* Button frame/check atlas selection and focus policy; final primitives typed. */
#include "native_gui_rom_views.h"
#include "native_button_drawing.h"
#include "native_button_data.h"
static void frame(u32 dc,const volatile Rect *r,u32 color,unsigned up)
{native_gui_Draw3DControlFrame(dc,r->left,r->top,r->right,r->bottom,(int)color,up);}
static void glyph(u32 dc,const volatile Rect *mark,int x,int y)
{native_gui_PutSubImageArea((int)dc,mark->left,mark->top,BUTTON_MARK_WIDTH,BUTTON_MARK_HEIGHT,
    (unsigned char*)GUI_BUTTON_GLYPHS,x,y);}
static inline __attribute__((always_inline)) unsigned mark_row(unsigned type)
{
    return (type==BBK_STY_BTN_RADIOBUTTON || type==BBK_STY_BTN_AUTORADIOBUTTON)?
        BUTTON_MARK_RADIO_Y:BUTTON_MARK_CHECK_Y;
}
FN(native_gui_button_DrawFrame)
void native_gui_button_DrawFrame(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&BBK_STY_BTN_TYPEMASK;
    if(type==BBK_STY_BTN_DEFPUSHBUTTON){native_gui_SetPenColor(dc,native_gui_GetSysPixelIndex(16));native_gui_Rectangle(dc,bounds->left,bounds->top,bounds->right,bounds->bottom);}
    if(type<=BBK_STY_BTN_DEFPUSHBUTTON){frame(dc,bounds,native_gui_GetWindowBkColor(control),1);return;}
    if(type==BBK_STY_BTN_CHECKBOX || type==BBK_STY_BTN_AUTOCHECKBOX ||
       type==BBK_STY_BTN_RADIOBUTTON || type==BBK_STY_BTN_3STATE ||
       type==BBK_STY_BTN_AUTO3STATE || type==BBK_STY_BTN_AUTORADIOBUTTON){
        if(style&BBK_STY_BTN_PUSHLIKE){frame(dc,bounds,native_gui_GetWindowBkColor(control),1);return;}
        glyph(dc,mark,(style&BBK_WS_DISABLED)?BUTTON_MARK_SHADED_X:BUTTON_MARK_OFF_X,mark_row(type));
    }
}
FN(native_gui_button_DrawCheck)
void native_gui_button_DrawCheck(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&BBK_STY_BTN_TYPEMASK;
    if(type!=BBK_STY_BTN_CHECKBOX && type!=BBK_STY_BTN_AUTOCHECKBOX &&
       type!=BBK_STY_BTN_RADIOBUTTON && type!=BBK_STY_BTN_3STATE &&
       type!=BBK_STY_BTN_AUTO3STATE && type!=BBK_STY_BTN_AUTORADIOBUTTON)return;
    if(style&BBK_STY_BTN_PUSHLIKE){frame(dc,bounds,native_gui_GetSysPixelIndex(7),0);return;}
    glyph(dc,mark,(style&BBK_WS_DISABLED)?BUTTON_MARK_DISABLED_ON_X:BUTTON_MARK_ON_X,mark_row(type));
}
FN(native_gui_button_DrawThreeState)
void native_gui_button_DrawThreeState(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&BBK_STY_BTN_TYPEMASK;if((type==BBK_STY_BTN_3STATE || type==BBK_STY_BTN_AUTO3STATE)&&!(style&BBK_STY_BTN_PUSHLIKE))glyph(dc,mark,BUTTON_MARK_SHADED_X,BUTTON_MARK_CHECK_Y);
}
FN(native_gui_button_DrawPressed)
void native_gui_button_DrawPressed(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&BBK_STY_BTN_TYPEMASK;
    if(type<=BBK_STY_BTN_DEFPUSHBUTTON){frame(dc,bounds,native_gui_GetWindowBkColor(control),0);native_gui_OffsetRect((void*)content,1,1);return;}
    if(type!=BBK_STY_BTN_CHECKBOX && type!=BBK_STY_BTN_AUTOCHECKBOX &&
       type!=BBK_STY_BTN_RADIOBUTTON && type!=BBK_STY_BTN_3STATE &&
       type!=BBK_STY_BTN_AUTO3STATE && type!=BBK_STY_BTN_AUTORADIOBUTTON)return;
    if(style&BBK_STY_BTN_PUSHLIKE){frame(dc,bounds,native_gui_GetSysPixelIndex(7),0);native_gui_OffsetRect((void*)content,1,1);return;}
    glyph(dc,mark,(BUTTON_DATA_WORD(GUI_WINDOW_WORD(control,control_state),status)&BBK_STA_BTN_CHECKED)?
        BUTTON_MARK_PRESSED_ON_X:BUTTON_MARK_SHADED_X,mark_row(type));
}
FN(native_gui_button_DrawFocus)
void native_gui_button_DrawFocus(u32 control,u32 dc,u32 style,const volatile Rect *bounds,const volatile Rect *content,const volatile Rect *mark)
{
    unsigned type=style&BBK_STY_BTN_TYPEMASK;
    if(type<=BBK_STY_BTN_DEFPUSHBUTTON || ((type==BBK_STY_BTN_CHECKBOX || type==BBK_STY_BTN_AUTOCHECKBOX ||
       type==BBK_STY_BTN_3STATE || type==BBK_STY_BTN_AUTO3STATE)&&(style&BBK_STY_BTN_PUSHLIKE))){
        native_gui_FocusRect(dc,add32(bounds->left,4),add32(bounds->top,4),sub32(bounds->right,4),sub32(bounds->bottom,4));return;
    }
    if(type==BBK_STY_BTN_CHECKBOX || type==BBK_STY_BTN_AUTOCHECKBOX ||
       type==BBK_STY_BTN_3STATE || type==BBK_STY_BTN_AUTO3STATE){
        Rect text;native_gui_button_CalcTextRect(control,dc,style,content,&text);
        native_gui_FocusRect(dc,sub32(text.left,1),sub32(text.top,1),add32(text.right,1),add32(text.bottom,1));return;
    }
    if(type==BBK_STY_BTN_OWNERDRAW)native_gui_button_InvertBox(dc,bounds->left,bounds->top,add32(sub32(bounds->right,bounds->left),1),add32(sub32(bounds->bottom,bounds->top),1));
}
