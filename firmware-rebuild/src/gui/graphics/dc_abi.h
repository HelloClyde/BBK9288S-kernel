#ifndef PRIVATE_DC_ABI_H
#define PRIVATE_DC_ABI_H
#include "native_gui_dc_fields.h"
#include "clip_abi.h"
typedef struct { ClipRgn region;u32 version; } ClipState;
typedef struct native_gui_device_context {
    u32 type,flags,busy,window,gc;
    struct NativeGuiDcFields fields;
    ClipRgn logical,effective;
    volatile ClipState *state;
    u32 version;
} DC;
_Static_assert(sizeof(DC)==212 && offsetof(DC,logical)==148 && offsetof(DC,effective)==176 && offsetof(DC,state)==204,"native DC ABI");
#include "native_gui_gal_output.h"
#define D32(d,n) (*(volatile u32*)((volatile u8*)(d)+(n)))
#define I32(d,n) (*(volatile int*)((volatile u8*)(d)+(n)))
#define W32(w,n) (*(volatile u32*)((u32)(w)+(n)))
#define R64(d) ((volatile Rect*)((volatile u8*)(d)+BBK_DC_AT(bounds)))
_Static_assert(offsetof(DC,fields)==BBK_DC_PREFIX(fields) && offsetof(DC,fields.bounds)==BBK_DC_AT(bounds),"DC drawing fields");
_Static_assert(offsetof(DC,logical)==BBK_DC_LOGICAL && offsetof(DC,logical.head)==BBK_DC_LOGICAL_HEAD &&
               offsetof(ClipNode,next)==BBK_DC_NODE_NEXT,"clip query fields");
extern volatile DC native_gui_screen_dc,native_gui_cached_dc[];
extern volatile GALPrefix *volatile native_gui_gal_output;
extern volatile u32 native_gui_system_pixels[17];
struct T_GUI_LogFont;
extern struct T_GUI_LogFont native_gui_font_system_logfont;
extern volatile Rect native_gui_desktop_outer;
extern volatile ClipState native_gui_screen_clip_state;
extern volatile BlockHeap native_gui_clip_node_heap;
u32 native_runtime_malloc(unsigned);
#include "native_runtime_integer.h"
void native_gui_InitClipRgn(volatile ClipRgn*,BlockHeap*);
void native_gui_InitBlockDataHeap(volatile BlockHeap*,unsigned,unsigned);
void native_gui_DestroyBlockDataHeap(volatile BlockHeap*);
int native_gui_SetClipRgn(volatile ClipRgn*,const volatile Rect*);
int native_gui_ClipRgnCopy(volatile ClipRgn*,const volatile ClipRgn*);
int native_gui_IntersectClipRect(volatile ClipRgn*,const volatile Rect*);
#include "native_gui_window_drawing.h"
int native_gui_AddClipRect(volatile ClipRgn*,const volatile Rect*);
void native_gui_internal_ClipDCToParents(volatile ClipRgn*,u32);
void native_gui_internal_InitializeWindowDC(volatile DC*,u32,unsigned);
void native_gui_internal_InitCachedRegions(void);
void native_gui_internal_InitScreenDC(void);
INLINE volatile DC *screen_if_zero(volatile DC *dc){return dc?dc:&native_gui_screen_dc;}
#endif
