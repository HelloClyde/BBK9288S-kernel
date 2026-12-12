#ifndef PRIVATE_RASTER_PIXEL_H
#define PRIVATE_RASTER_PIXEL_H
typedef unsigned int u32;
typedef unsigned char u8;
typedef struct raster_gc GC;
typedef struct T_GAL_GraphicContext SDKGC;
#ifndef GUI_GC_USE_SDK_COLOR_TYPES
typedef struct {u8 r,g,b,a;} T_GUI_COLOR;
#endif
typedef T_GUI_COLOR GCColor;
typedef void (*PixelWrite)(volatile GC*,int,int,u32);
typedef u32 (*PixelRead)(volatile GC*,int,int);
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
    u32 opaque100[2];
    PixelWrite write_pixel;
    PixelRead read_pixel;
    u32 opaque116;
    void (*put_hline)(SDKGC*,int,int,int,void*);
    void (*get_hline)(SDKGC*,int,int,int,void*);
    u32 opaque128;
    void (*put_vline)(SDKGC*,int,int,int,void*);
    void (*get_vline)(SDKGC*,int,int,int,void*);
    void (*blit)(volatile GC*,int,int,int,int,volatile GC*,int,int);
    void (*put_box)(volatile GC*,int,int,int,int,void*,int);
    void (*get_box)(SDKGC*,int,int,int,int,void*,int);
    void (*put_box_mask)(volatile GC*,int,int,int,int,void*,int,u32);
    void (*copy_box)(volatile GC*,int,int,int,int,int,int);
    u32 opaque160;
    int (*put_image_area)(SDKGC*,unsigned,unsigned,unsigned,unsigned,u8*,int,int,int);
};
_Static_assert(__builtin_offsetof(GC,put_box)==144 && __builtin_offsetof(GC,put_box_mask)==152,"GC bitmap ABI");
_Static_assert(sizeof(GC)==168,"GC size");
_Static_assert(__builtin_offsetof(GC,put_hline)==120 && __builtin_offsetof(GC,get_hline)==124 && __builtin_offsetof(GC,put_vline)==132 && __builtin_offsetof(GC,get_vline)==136 && __builtin_offsetof(GC,get_box)==148 && __builtin_offsetof(GC,put_image_area)==164,"remaining GC SDK fields");
_Static_assert(__builtin_offsetof(GC,blit)==140 && __builtin_offsetof(GC,copy_box)==156,"GC copy methods");
_Static_assert(__builtin_offsetof(GC,write_pixel)==108,"GC pixel ABI");
extern volatile u32 native_gui_fb_shadow_enabled;
extern volatile u8 *volatile native_gui_fb_shadow_pixels;
extern volatile u32 native_gui_fb_read_width;
extern const volatile u8 native_gui_fb_pixel_masks[];
#define FN(name) __attribute__((section(".c_"#name),used,noinline))
void native_gui_packed2_read_pixel(volatile u8*,int,int,volatile u8*);
void native_gui_fb2_DrawPixel(volatile GC*,int,int,u32);
u32 native_gui_fb2_ReadPixel(volatile GC*,int,int);
int native_gui_gal_SetClipping(volatile GC*,int,int,int,int);
void native_gui_gal_DisableClipping(volatile GC*);
void native_gui_gal_EnableClipping(volatile GC*);
int native_gui_gal_GetClipping(volatile GC*,volatile int*,volatile int*,volatile int*,volatile int*);
int native_gui_gc_ClipPoint(volatile GC*,int,int);
int native_gui_gal_DrawPixel(volatile GC*,int,int,u32);
int native_gui_gal_GetPixel(volatile GC*,int,int,volatile u32*);
#endif
