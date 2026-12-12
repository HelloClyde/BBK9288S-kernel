#ifndef PRIVATE_DC_ABI_H
#define PRIVATE_DC_ABI_H
#include "clip_abi.h"
typedef struct { ClipRgn region;u32 version; } ClipState;
typedef struct native_gui_device_context {
    u32 type,flags,busy,window,gc;
    u8 opaque20[128];
    ClipRgn logical,effective;
    volatile ClipState *state;
    u32 version;
} DC;
_Static_assert(sizeof(DC)==212 && offsetof(DC,logical)==148 && offsetof(DC,effective)==176 && offsetof(DC,state)==204,"native DC ABI");
struct raster_gc;
struct T_GAL_GraphicContext;
typedef int (*GCProperty)(volatile struct raster_gc*);
struct T_GAL_GraphicContext;
typedef int (*GALBitsPerPixel)(struct T_GAL_GraphicContext*);
typedef int (*GALProperty)(struct T_GAL_GraphicContext*);
typedef int (*AllocateGC)(struct T_GAL_GraphicContext*,int,int,int,struct T_GAL_GraphicContext**);
typedef void (*FreeGC)(struct T_GAL_GraphicContext*);
struct raster_gc;
typedef struct {
    u32 physical;int bytes,bits,width,height,colors;u32 grayscale;
    GCProperty bytes_fn;GALBitsPerPixel bits_fn;GALProperty width_fn,height_fn,colors_fn;
    AllocateGC allocate;FreeGC release;
    void (*disable_clipping)(volatile struct raster_gc*);
    u32 opaque60[2];
    int (*set_clipping)(volatile struct raster_gc*,int,int,int,int);
    u32 opaque72[3];
    int (*get_foreground)(volatile struct raster_gc*,volatile u32*);
    int (*set_foreground)(volatile struct raster_gc*,u32);
    u32 opaque92[8];
    int (*fill_box)(volatile struct raster_gc*,int,int,int,int,u32);
    int (*put_box)(volatile struct raster_gc*,int,int,int,int,void*);
    int (*get_box)(struct T_GAL_GraphicContext*,int,int,int,int,void*);
    int (*put_box_mask)(volatile struct raster_gc*,int,int,int,int,void*,u32);
    int (*scale_box)(volatile struct raster_gc*,int,int,void*,int,int,void*);
    int (*copy_box)(volatile struct raster_gc*,int,int,int,int,int,int);
    int (*cross_blit)(volatile struct raster_gc*,int,int,int,int,volatile struct raster_gc*,int,int);
    int (*draw_hline)(volatile struct raster_gc*,int,int,int,u32);
    u32 opaque156[2];
    int (*draw_vline)(volatile struct raster_gc*,int,int,int,u32);
    u32 opaque168[5];
    int (*line)(volatile struct raster_gc*,int,int,int,int,u32);
    int (*rectangle)(volatile struct raster_gc*,int,int,int,int,u32);
} GALPrefix;
_Static_assert(offsetof(GALPrefix,get_box)==132,"GAL actual GetBox selector");
_Static_assert(offsetof(GALPrefix,put_box)==128 && offsetof(GALPrefix,put_box_mask)==136 && offsetof(GALPrefix,scale_box)==140,"GAL bitmap ABI");
_Static_assert(offsetof(GALPrefix,get_foreground)==84 && offsetof(GALPrefix,set_foreground)==88 && offsetof(GALPrefix,fill_box)==124,"GAL foreground/fill ABI");
_Static_assert(offsetof(GALPrefix,set_clipping)==68 && offsetof(GALPrefix,copy_box)==144 && offsetof(GALPrefix,cross_blit)==148,"GAL copy methods");
_Static_assert(offsetof(GALPrefix,allocate)==48 && offsetof(GALPrefix,release)==52,"GAL output ABI");
_Static_assert(offsetof(GALPrefix,get_box)==132,"GAL SDK GetBox method");
_Static_assert(offsetof(GALPrefix,disable_clipping)==56,"GAL clipping disable method");
_Static_assert(offsetof(GALPrefix,bits_fn)==32 && offsetof(GALPrefix,draw_hline)==152 && offsetof(GALPrefix,draw_vline)==164 && offsetof(GALPrefix,line)==188 && offsetof(GALPrefix,rectangle)==192,"GAL property/outline fields");
#define D32(d,n) (*(volatile u32*)((volatile u8*)(d)+(n)))
#define I32(d,n) (*(volatile int*)((volatile u8*)(d)+(n)))
#define W32(w,n) (*(volatile u32*)((u32)(w)+(n)))
#define R64(d) ((volatile Rect*)((volatile u8*)(d)+64))
extern volatile DC native_gui_screen_dc,native_gui_cached_dc[];
extern volatile GALPrefix *volatile native_gui_gal_output;
extern volatile u32 native_gui_system_pixels[17];
extern volatile u8 native_gui_default_font[];
extern volatile Rect native_gui_desktop_outer;
extern volatile ClipState native_gui_screen_clip_state;
extern volatile BlockHeap native_gui_clip_node_heap;
u32 native_runtime_malloc(unsigned);
unsigned native_runtime_map_divide(unsigned,unsigned);
void native_gui_InitClipRgn(volatile ClipRgn*,BlockHeap*);
void native_gui_InitBlockDataHeap(volatile BlockHeap*,unsigned,unsigned);
void native_gui_DestroyBlockDataHeap(volatile BlockHeap*);
int native_gui_SetClipRgn(volatile ClipRgn*,const volatile Rect*);
int native_gui_ClipRgnCopy(volatile ClipRgn*,const volatile ClipRgn*);
int native_gui_IntersectClipRect(volatile ClipRgn*,const volatile Rect*);
int native_gui_AddClipRect(volatile ClipRgn*,const volatile Rect*);
void native_gui_internal_ClipDCToParents(volatile ClipRgn*,u32);
void native_gui_internal_InitializeWindowDC(volatile DC*,u32,unsigned);
void native_gui_internal_InitCachedRegions(void);
void native_gui_internal_InitScreenDC(void);
INLINE volatile DC *screen_if_zero(volatile DC *dc){return dc?dc:&native_gui_screen_dc;}
#endif
