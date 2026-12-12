#ifndef GUI_GC_LIFECYCLE_H
#define GUI_GC_LIFECYCLE_H
#include "dc_abi.h"
#undef FN
#include "raster_pixel.h"
/* Internal volatile view of SDK GC/output records: same fields, explicit RAM accesses. */
typedef struct {
 int width,height,bpp,planes;
 volatile u8 *(*open)(SDKGC*);
 void (*set_palette)(SDKGC*,int,int,GCColor*);
 void (*get_palette)(SDKGC*,int,int,GCColor*);
 u32 methods[15];
} PhysicalDriver;
_Static_assert(__builtin_offsetof(PhysicalDriver,methods)==28,"driver methods");
_Static_assert(__builtin_offsetof(GC,open)==72 && __builtin_offsetof(GC,map_mem)==92,"GC lifecycle methods");
extern volatile PhysicalDriver native_gui_fb2_driver;
extern volatile PhysicalDriver *volatile native_gui_fb2_driver_pointer;
extern volatile GC native_gui_physical_gc_template;
extern volatile GC *volatile native_gui_physical_gc;
extern volatile GALPrefix native_gui_output_template;
extern volatile u8 *volatile native_gui_fb_front_pixels;
extern const volatile u8 native_gui_color_palette[];
u32 native_runtime_memcpy(u32,u32,unsigned);
u32 native_runtime_memset(u32,u32,unsigned);
void native_runtime_free(u32);
u32 native_gui_gal_MapColor(volatile GC*,const volatile u8*);
int native_gui_gal_SetColorfulPalette(SDKGC*);
int native_gui_gc_MemGCBoxSize(volatile GC*,int,int,int,int,unsigned*,unsigned*);
#endif
