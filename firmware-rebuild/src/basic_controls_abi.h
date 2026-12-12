#ifndef PRIVATE_BASIC_CONTROLS_ABI_H
#define PRIVATE_BASIC_CONTROLS_ABI_H
#include "desktop_abi.h"
struct T_GUI_LogFont;
#include "native_gui_bitmap.h"
typedef struct {u32 status,image;} ButtonData;
typedef struct native_gui_class_info {native_addr32 name;unsigned mask,style,background;native_proc4 callback;unsigned additional_data;} BasicClassInfo;
_Static_assert(sizeof(ButtonData)==8 && sizeof(BasicClassInfo)==24,"basic control ABI");
extern const char native_gui_button_class_name[],native_gui_static_class_name[];
extern const u8 native_gui_button_state_bitmap[];
extern volatile u32 native_gui_static_saved_color,native_gui_static_saved_background;
extern volatile u8 native_gui_static_transparent,native_gui_static_capture_first;
u32 native_gui_internal_ControlByKind(u32);
int native_gui_DefaultControlProc(int,int,u32,u32);
u32 native_gui_GetClientRect(u32,u32*);
u32 native_gui_GetWindowBkColor(u32);
u32 native_gui_GetWindowStyle(u32);
u32 native_gui_GetWindowCaption(u32);
u32 native_gui_GetCapture(void);
u32 native_gui_SetCapture(u32);
void native_gui_ReleaseCapture(void);
u32 native_gui_GetParent(u32);
u32 native_gui_UnregisterWindowClass(u32);
u32 native_runtime_strlen(u32);
u32 native_runtime_calloc(unsigned,unsigned);
volatile DC *native_gui_BeginPaint(u32);
void native_gui_EndPaint(u32,volatile DC*);
u32 native_runtime_strcpy(u32,u32);
u32 native_gui_caption_alloc(int);
void native_gui_caption_free(u32);
int native_gui_button_proc(int,int,u32,u32);
int native_gui_static_proc(int,int,u32,u32);
u32 native_gui_backend_BasicSystemColor(unsigned);
void native_gui_backend_BasicRectangle(int,int,int,int,int);
void native_gui_backend_BasicFocusRect(int,int,int,int,int);
u32 native_gui_backend_BasicSetBkColor(u32,u32);
u32 native_gui_backend_BasicSetBkMode(u32,u32);
u32 native_gui_backend_BasicSetTextColor(u32,u32);
u32 native_gui_backend_BasicSetPenColor(u32,u32);
u32 native_gui_backend_BasicSetBrushColor(u32,u32);
void native_gui_backend_BasicFillBox(int,int,int,int,int);
void native_gui_backend_Basic3DFrame(int,int,int,int,int,int,unsigned);
void native_gui_backend_Basic3DDown(int,int,int,int,int,int);
void native_gui_backend_Basic3DBorder(int,int,int,int,int);
void native_gui_backend_BasicDrawBitmap(int,int,int,int,int,T_GUI_Bitmap*);
void native_gui_backend_BasicDrawIcon(int,int,int,int,int,int);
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
#define native_gui_backend_BasicDrawTextEx basic_DrawTextEx
int native_gui_backend_BasicFontHeight(void);
int native_gui_backend_BasicFontWidth(void);
struct T_GUI_LogFont *native_gui_backend_BasicGetSystemFont(void);
struct T_GUI_LogFont *native_gui_backend_BasicSelectFont(int,struct T_GUI_LogFont*);
u32 native_gui_backend_BasicSetWindowBkColor(u32,u32);
u32 native_gui_backend_BasicSetWindowText(u32,u32);
int native_gui_backend_BasicTextOutLen(int,int,int,const signed char*,int);
#include "native_gui_image_area.h"
/* Convert legacy address-valued arguments as data, preserving the SDK call ABI. */
static inline void native_gui_backend_BasicPutSubImage(u32 dc,int x,int y,int w,int h,u32 image,int dx,int dy)
{native_gui_PutSubImageArea((int)dc,x,y,w,h,(unsigned char*)image,dx,dy);}
void native_gui_LPtoSP(u32,volatile int*);
void native_gui_backend_BasicSaveScreen(int,int,int,int,u32);
void native_gui_backend_BasicPutSaved(volatile DC*,int,int,int,int,u32);
#include "native_gui_menu_support.h"
static inline void native_gui_backend_BasicRestoreScreen(int x,int y,int w,int h,u32 p)
{native_gui_PutSavedBoxOnScreen(x,y,w,h,(void*)p);}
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
u32 native_gui_GetSysPixelIndex(unsigned);
u32 native_gui_SetBkColor(u32,u32);
u32 native_gui_SetBrushColor(u32,u32);
u32 native_gui_SetPenColor(u32,u32);
u32 native_gui_SetBkMode(u32,u32);
u32 native_gui_SetTextColor(u32,u32);
struct T_GUI_LogFont *native_gui_GetSystemFont(void);
struct T_GUI_LogFont *native_gui_SelectFont(int,struct T_GUI_LogFont*);
u32 native_gui_SetWindowBkColor(u32,u32);
unsigned native_gui_SetWindowCaption(u32,u32);
void native_gui_ScreenToClient(u32,volatile int*,volatile int*);
void native_gui_OffsetRect(volatile Rect*,int,int);
#endif
