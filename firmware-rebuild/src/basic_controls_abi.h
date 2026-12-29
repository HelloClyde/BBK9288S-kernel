#ifndef PRIVATE_BASIC_CONTROLS_ABI_H
#define PRIVATE_BASIC_CONTROLS_ABI_H
#include "desktop_abi.h"
struct T_GUI_LogFont;
#include "native_gui_bitmap.h"
typedef struct {u32 status,image;} ButtonData;
#include "native_gui_class_records.h"
typedef struct native_gui_class_info BasicClassInfo;
_Static_assert(sizeof(ButtonData)==8 && sizeof(BasicClassInfo)==24,"basic control ABI");
extern volatile u32 native_gui_static_saved_color,native_gui_static_saved_background;
extern volatile u8 native_gui_static_transparent,native_gui_static_capture_first;
u32 native_gui_internal_ControlByKind(u32);
int native_gui_DefaultControlProc(int,int,u32,u32);
#include "native_gui_window_calls.h"
u32 native_gui_GetWindowBkColor(u32);
u32 native_gui_GetWindowStyle(u32);
u32 native_gui_GetWindowCaption(u32);
#include "native_gui_hook_calls.h"
#include "native_runtime_bytes.h"
u32 native_runtime_calloc(unsigned,unsigned);
volatile DC *native_gui_BeginPaint(u32);
void native_gui_EndPaint(u32,volatile DC*);
int native_gui_button_proc(int,int,u32,u32);
int native_gui_static_proc(int,int,u32,u32);
/* The SDK and built-in controls call the same C drawing providers. */
#include "native_gui_frames.h"
#include "native_gui_fillbox.h"
#include "native_gui_focus_rect_api.h"
#include "native_gui_system_font_metrics.h"
#include "native_gui_text_calls.h"
unsigned native_gui_SetWindowText(unsigned,unsigned);
void native_gui_DrawIcon(int,int,int,int,int,int);
#include "native_gui_text_draw.h"
/* Ordinary C representation conversion, not a function-pointer ABI cast. */
static inline __attribute__((always_inline)) int basic_DrawTextEx(u32 dc,u32 text,int count,u32 address,int indent,unsigned format)
{
    volatile Rect *rectangle=(volatile Rect*)address;
    T_GUI_Rect sdk_rectangle={rectangle->left,rectangle->top,rectangle->right,rectangle->bottom};
    int answer=native_gui_DrawTextEx((int)dc,(const signed char*)text,count,&sdk_rectangle,indent,format);
    rectangle->left=sdk_rectangle.left;rectangle->top=sdk_rectangle.top;
    rectangle->right=sdk_rectangle.right;rectangle->bottom=sdk_rectangle.bottom;
    return answer;
}
#include "native_gui_image_area.h"
#include "native_gui_menu_support.h"
void native_gui_LPtoSP(u32,volatile int*);
void native_gui_SaveScreenBox(int,int,int,int,u32);
void native_gui_PutSavedBoxOnDC(volatile DC*,int,int,int,int,u32);
void native_gui_button_CalcRects(u32,u32,volatile Rect*,volatile Rect*,volatile Rect*);
void native_gui_button_CalcTextRect(u32,u32,u32,const volatile Rect*,volatile Rect*);
void native_gui_button_DrawContent(u32,u32,u32,const volatile Rect*);
void native_gui_button_DrawFrame(u32,u32,u32,const volatile Rect*,const volatile Rect*,const volatile Rect*);
void native_gui_button_DrawCheck(u32,u32,u32,const volatile Rect*,const volatile Rect*,const volatile Rect*);
void native_gui_button_DrawThreeState(u32,u32,u32,const volatile Rect*,const volatile Rect*,const volatile Rect*);
void native_gui_button_DrawPressed(u32,u32,u32,const volatile Rect*,const volatile Rect*,const volatile Rect*);
void native_gui_button_InvertBox(u32,int,int,int,int);
void native_gui_button_DrawFocus(u32,u32,u32,const volatile Rect*,const volatile Rect*,const volatile Rect*);
u32 native_gui_button_ClearRadioGroup(u32);
u32 native_gui_static_CaptureBackground(u32);
void native_gui_static_RestoreBackground(u32,u32);
#include "native_gui_window_drawing.h"
u32 native_gui_SetBrushColor(u32,u32);
u32 native_gui_SetBkMode(u32,u32);
u32 native_gui_SetTextColor(u32,u32);
struct T_GUI_LogFont *native_gui_GetSystemFont(void);
struct T_GUI_LogFont *native_gui_SelectFont(int,struct T_GUI_LogFont*);
u32 native_gui_SetWindowBkColor(u32,u32);
unsigned native_gui_SetWindowCaption(u32,u32);
void native_gui_OffsetRect(volatile Rect*,int,int);
#endif
