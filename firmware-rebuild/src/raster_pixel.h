#ifndef PRIVATE_RASTER_PIXEL_H
#define PRIVATE_RASTER_PIXEL_H
typedef unsigned int u32;
typedef unsigned char u8;
typedef struct raster_gc GC;
typedef struct T_GAL_GraphicContext SDKGC;
#include "native_gui_gc_color.h"
typedef void (*PixelWrite)(volatile GC*,int,int,u32);
typedef u32 (*PixelRead)(volatile GC*,int,int);
typedef void (*RawFill)(volatile GC*,int,int,int,int,u32);
typedef void (*RawAxis)(volatile GC*,int,int,int,u32);
typedef int (*ClipPoint)(volatile GC*,int,int);
typedef u32 (*ColorMapper)(volatile GC*,const volatile u8*);
struct raster_gc {
    int width,height,virtual_width,virtual_height,planes,bpp,pitch,size;
    u32 foreground,background;
    int clipping,min_x,min_y,max_x,max_y,colors;
    u32 flags;
    volatile u8 *pixels;
    SDKGC *(*open)(SDKGC*);
    void (*close)(SDKGC*);
    void (*set_palette)(SDKGC*,int,int,GCColor*);
    void (*get_palette)(SDKGC*,int,int,GCColor*);
    SDKGC *(*allocate_mem)(SDKGC*);
    int (*map_mem)(SDKGC*,int,int,int,int,int,int,void*);
    void (*free_mem)(SDKGC*);
    ClipPoint clip_point;
    RawFill fill_rect;
    PixelWrite write_pixel;
    PixelRead read_pixel;
    RawAxis draw_hline;
    void (*put_hline)(SDKGC*,int,int,int,void*);
    void (*get_hline)(SDKGC*,int,int,int,void*);
    RawAxis draw_vline;
    void (*put_vline)(SDKGC*,int,int,int,void*);
    void (*get_vline)(SDKGC*,int,int,int,void*);
    void (*blit)(volatile GC*,int,int,int,int,volatile GC*,int,int);
    void (*put_box)(volatile GC*,int,int,int,int,void*,int);
    void (*get_box)(SDKGC*,int,int,int,int,void*,int);
    void (*put_box_mask)(volatile GC*,int,int,int,int,void*,int,u32);
    void (*copy_box)(volatile GC*,int,int,int,int,int,int);
    ColorMapper map_color;
    int (*put_image_area)(SDKGC*,unsigned,unsigned,unsigned,unsigned,u8*,int,int,int);
};
_Static_assert(__builtin_offsetof(GC,put_box)==144 && __builtin_offsetof(GC,put_box_mask)==152,"GC bitmap ABI");
_Static_assert(sizeof(GC)==168,"GC size");
_Static_assert(__builtin_offsetof(GC,clip_point)==100 && __builtin_offsetof(GC,fill_rect)==104 &&
               __builtin_offsetof(GC,draw_hline)==116 && __builtin_offsetof(GC,draw_vline)==128 &&
               __builtin_offsetof(GC,map_color)==160,"graphics context selectors");
_Static_assert(__builtin_offsetof(GC,put_hline)==120 && __builtin_offsetof(GC,get_hline)==124 && __builtin_offsetof(GC,put_vline)==132 && __builtin_offsetof(GC,get_vline)==136 && __builtin_offsetof(GC,get_box)==148 && __builtin_offsetof(GC,put_image_area)==164,"remaining GC SDK fields");
_Static_assert(__builtin_offsetof(GC,blit)==140 && __builtin_offsetof(GC,copy_box)==156,"GC copy methods");
_Static_assert(__builtin_offsetof(GC,write_pixel)==108,"GC pixel ABI");
extern volatile u32 native_gui_fb_shadow_enabled;
extern volatile u8 *volatile native_gui_fb_shadow_pixels;
extern volatile int native_gui_screen_width;
/* Preserve the framebuffer math in the unsigned domain. */
#define native_gui_fb_read_width ((u32)native_gui_screen_width)
#define FN(name) __attribute__((section(".c_"#name),used,noinline))
#include "native_gui_raster_calls.h"
#endif
