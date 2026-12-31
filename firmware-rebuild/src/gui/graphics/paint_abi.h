#ifndef PRIVATE_PAINT_ABI_H
#define PRIVATE_PAINT_ABI_H
#include "native_recovered_calls.h"
#include "dc_abi.h"
#include "native_window_fields.h"
_Static_assert(sizeof(((struct NativeWindowFields*)0)->invalid_region)==sizeof(ClipRgn),
               "embedded invalid region");
#define INVALID(w) ((volatile ClipRgn*)GUI_WINDOW_ADDR(w,invalid_region))
#define KIND(w) (*(volatile short*)GUI_WINDOW_ADDR(w,kind))
#define TAG(w) (*(volatile short*)GUI_WINDOW_ADDR(w,tag))
extern volatile u32 native_gui_fb_shadow_enabled,native_gui_display_backend_active;
int native_gui_IsCovered(const volatile Rect*,const volatile Rect*);
int native_gui_SubtractClipRect(volatile ClipRgn*,const volatile Rect*);
int native_gui_internal_RefreshDCClip(volatile DC*,unsigned);
volatile DC *native_gui_GetClientDC(u32);
void native_gui_ReleaseDC(volatile DC*);
void native_gui_SetMapMode(volatile DC*,int);
void native_gui_ClientToScreen(u32,volatile int*,volatile int*);
void native_gui_SelectClipRect(volatile DC*,const volatile Rect*);
void native_gui_SelectClipRegion(volatile DC*,const volatile ClipRgn*);
void native_gui_SetInstantPaint(unsigned);
void native_gui_MemToScreen(int,int,int,int);
void native_gui_SaveScreenBox(int,int,int,int,u32);
void native_gui_PutSavedBoxOnDC(volatile DC*,int,int,int,int,u32);
void native_gui_internal_PrepareCaret(u32);
void native_gui_internal_PropagateInvalidation(u32,const volatile Rect*,const volatile Rect*);
void native_gui_internal_InvalidateDescendants(u32,const volatile Rect*,unsigned);
int native_gui_internal_InvalidateRect(u32,const volatile Rect*,unsigned);
int native_gui_InvalidateRect(u32,const volatile Rect*,unsigned);
#endif
