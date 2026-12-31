/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_GAL_OUTPUT_H
#define NATIVE_GUI_GAL_OUTPUT_H
#include <stddef.h>
#include "native_gui_gc_color.h"
typedef unsigned char u8;
typedef unsigned int u32;
typedef struct T_GAL_GraphicContext SDKGC;
/* Same storage as the boot property and drawing records. Methods using
 * volatile raster_gc take the original internal C provider types. */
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
    /* SetGc is optional and null on the original 9288S. It is a
     * separate SDK slot preceding the two actual clip toggles. */
    void (*set_gc)(SDKGC*);
    void (*enable_clipping)(volatile struct raster_gc*);
    void (*disable_clipping)(volatile struct raster_gc*);
    int (*set_clipping)(volatile struct raster_gc*,int,int,int,int);
    int (*get_clipping)(volatile struct raster_gc*,volatile int*,volatile int*,volatile int*,volatile int*);
    int (*get_background)(SDKGC*,unsigned*);
    int (*set_background)(SDKGC*,unsigned);
    int (*get_foreground)(volatile struct raster_gc*,volatile u32*);
    int (*set_foreground)(volatile struct raster_gc*,u32);
    u32 (*map_color)(volatile struct raster_gc*,const volatile u8*);
    int (*unmap_pixel)(volatile struct raster_gc*,u32,volatile u8*);
    int (*pack_colors)(SDKGC*,void*,GCColor*,int);
    int (*unpack_pixels)(SDKGC*,void*,GCColor*,int);
    int (*get_palette)(SDKGC*,int,int,GCColor*);
    int (*set_palette)(SDKGC*,int,int,GCColor*);
    int (*set_colorful_palette)(SDKGC*);
    unsigned (*box_size)(SDKGC*,int,int);
    int (*fill_box)(volatile struct raster_gc*,int,int,int,int,u32);
    int (*put_box)(volatile struct raster_gc*,int,int,int,int,void*);
    int (*get_box)(struct T_GAL_GraphicContext*,int,int,int,int,void*);
    int (*put_box_mask)(volatile struct raster_gc*,int,int,int,int,void*,u32);
    int (*scale_box)(volatile struct raster_gc*,int,int,void*,int,int,void*);
    int (*copy_box)(volatile struct raster_gc*,int,int,int,int,int,int);
    int (*cross_blit)(volatile struct raster_gc*,int,int,int,int,volatile struct raster_gc*,int,int);
    int (*draw_hline)(volatile struct raster_gc*,int,int,int,u32);
    int (*put_hline)(SDKGC*,int,int,int,void*);
    int (*get_hline)(SDKGC*,int,int,int,void*);
    int (*draw_vline)(volatile struct raster_gc*,int,int,int,u32);
    int (*put_vline)(SDKGC*,int,int,int,void*);
    int (*get_vline)(SDKGC*,int,int,int,void*);
    int (*draw_pixel)(volatile struct raster_gc*,int,int,u32);
    int (*get_pixel)(volatile struct raster_gc*,int,int,volatile u32*);
    int (*circle)(SDKGC*,int,int,int,u32);
    int (*line)(volatile struct raster_gc*,int,int,int,int,u32);
    int (*rectangle)(volatile struct raster_gc*,int,int,int,int,u32);
} GALPrefix;
_Static_assert(offsetof(GALPrefix,get_box)==132,"GAL actual GetBox selector");
_Static_assert(offsetof(GALPrefix,put_box)==128 && offsetof(GALPrefix,put_box_mask)==136 && offsetof(GALPrefix,scale_box)==140,"GAL bitmap ABI");
_Static_assert(offsetof(GALPrefix,get_foreground)==84 && offsetof(GALPrefix,set_foreground)==88 && offsetof(GALPrefix,fill_box)==124,"GAL foreground/fill ABI");
_Static_assert(offsetof(GALPrefix,set_clipping)==68 && offsetof(GALPrefix,copy_box)==144 && offsetof(GALPrefix,cross_blit)==148,"GAL copy methods");
_Static_assert(offsetof(GALPrefix,allocate)==48 && offsetof(GALPrefix,release)==52,"GAL output ABI");
_Static_assert(offsetof(GALPrefix,get_box)==132,"GAL SDK GetBox method");
_Static_assert(offsetof(GALPrefix,set_gc)==56 && offsetof(GALPrefix,enable_clipping)==60 &&
               offsetof(GALPrefix,disable_clipping)==64,"optional SetGc and clipping methods");
_Static_assert(offsetof(GALPrefix,get_clipping)==72 && offsetof(GALPrefix,map_color)==92 &&
               offsetof(GALPrefix,get_palette)==108 && offsetof(GALPrefix,box_size)==120,"palette and mapping");
_Static_assert(offsetof(GALPrefix,put_hline)==156 && offsetof(GALPrefix,put_vline)==168 &&
               offsetof(GALPrefix,draw_pixel)==176 && offsetof(GALPrefix,circle)==184,"line and pixel methods");
_Static_assert(offsetof(GALPrefix,bits_fn)==32 && offsetof(GALPrefix,draw_hline)==152 && offsetof(GALPrefix,draw_vline)==164 && offsetof(GALPrefix,line)==188 && offsetof(GALPrefix,rectangle)==192,"GAL property/outline fields");
/* The last six output methods follow the 196-byte common display prefix.
 * The shared drawing API keeps using the prefix at byte zero. */
typedef struct {
    GALPrefix base;
    int (*draw_ellipse)(SDKGC*,int,int,int,int,u32);
    int (*draw_ellipse_arc)(SDKGC*,int,int,int,int,int,int,int,int,u32);
    int (*fill_ellipse_arc)(SDKGC*,int,int,int,int,int,int,int,int,u32);
    int (*draw_arc)(SDKGC*,int,int,int,int,int,u32);
    int (*put_image_area)(SDKGC*,int,int,int,int,u8*);
    int (*put_subimage_area)(SDKGC*,int,int,int,int,u8*,int,int);
} NativeGuiOutput;
_Static_assert(sizeof(GALPrefix)==196 && __builtin_offsetof(NativeGuiOutput,base)==0,"output prefix");
_Static_assert(__builtin_offsetof(NativeGuiOutput,draw_ellipse)==196 &&
               __builtin_offsetof(NativeGuiOutput,put_subimage_area)==216,"output callbacks");
_Static_assert(sizeof(NativeGuiOutput)==220 &&
               offsetof(NativeGuiOutput,draw_ellipse_arc)==200 &&
               offsetof(NativeGuiOutput,fill_ellipse_arc)==204 &&
               offsetof(NativeGuiOutput,draw_arc)==208 &&
               offsetof(NativeGuiOutput,put_image_area)==212,"complete GAL output");
#endif
