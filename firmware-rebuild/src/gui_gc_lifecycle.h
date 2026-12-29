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
 /* Installed in the GC in this order. The driver's open function
  * returns the framebuffer, not a GC, and remains distinct above. */
 __typeof__(((GC*)0)->write_pixel) write_pixel;
 __typeof__(((GC*)0)->read_pixel) read_pixel;
 __typeof__(((GC*)0)->draw_hline) draw_hline;
 __typeof__(((GC*)0)->put_hline) put_hline;
 __typeof__(((GC*)0)->get_hline) get_hline;
 __typeof__(((GC*)0)->draw_vline) draw_vline;
 __typeof__(((GC*)0)->put_vline) put_vline;
 __typeof__(((GC*)0)->get_vline) get_vline;
 __typeof__(((GC*)0)->blit) blit;
 __typeof__(((GC*)0)->put_box) put_box;
 __typeof__(((GC*)0)->get_box) get_box;
 __typeof__(((GC*)0)->put_box_mask) put_box_mask;
 __typeof__(((GC*)0)->copy_box) copy_box;
 __typeof__(((GC*)0)->map_color) map_color;
 __typeof__(((GC*)0)->put_image_area) put_image_area;
} PhysicalDriver;
_Static_assert(sizeof(PhysicalDriver)==88 &&
               __builtin_offsetof(PhysicalDriver,write_pixel)==28 &&
               __builtin_offsetof(PhysicalDriver,put_image_area)==84,"physical driver table");
_Static_assert(__builtin_offsetof(GC,open)==72 && __builtin_offsetof(GC,map_mem)==92,"GC lifecycle methods");
extern volatile PhysicalDriver native_gui_fb2_driver;
extern volatile PhysicalDriver *volatile native_gui_fb2_driver_pointer;
extern volatile GC native_gui_physical_gc_template;
extern volatile GC *volatile native_gui_physical_gc;
extern volatile NativeGuiOutput native_gui_output_template;
extern volatile u8 *volatile native_gui_fb_front_pixels;
#include "native_runtime_bytes.h"
void native_runtime_free(u32);
int native_gui_gal_SetColorfulPalette(SDKGC*);
int native_gui_gc_MemGCBoxSize(volatile GC*,int,int,int,int,unsigned*,unsigned*);
#endif
