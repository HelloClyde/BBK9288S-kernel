/* GC construction, owned memory and framebuffer initialization. */
#include "gui_gc_lifecycle.h"
FN(native_gui_fb2_InitializeBuffers)
u32 native_gui_fb2_InitializeBuffers(void)
{
 native_gui_fb_shadow_pixels=(void*)0x3c0000u;
 native_gui_fb_front_pixels=(void*)0x3c2580u;
 return (u32)native_gui_fb_front_pixels;
}
FN(native_gui_fb2_Open)
volatile u8 *native_gui_fb2_Open(SDKGC *gc)
{
 (void)gc;native_gui_fb2_InitializeBuffers();return native_gui_fb_front_pixels;
}
FN(native_gui_fb2_SetPalette)
void native_gui_fb2_SetPalette(SDKGC *gc,int first,int count,GCColor *colors)
{(void)gc;(void)first;(void)count;(void)colors;}
FN(native_gui_fb2_GetPalette)
void native_gui_fb2_GetPalette(SDKGC *gc,int first,int count,GCColor *colors)
{(void)gc;(void)first;(void)count;(void)colors;}
FN(native_gui_gc_Open)
SDKGC *native_gui_gc_Open(SDKGC *handle)
{
 volatile GC *gc=(volatile GC*)handle;
 native_gui_fb2_driver_pointer=&native_gui_fb2_driver;
 gc->pixels=(volatile u8*)native_gui_fb2_driver.open((SDKGC*)gc);
 volatile PhysicalDriver *driver=native_gui_fb2_driver_pointer;
 gc->virtual_width=driver->width;gc->width=gc->virtual_width;
 gc->virtual_height=driver->height;gc->height=gc->virtual_height;
 gc->planes=driver->planes;gc->bpp=driver->bpp;
 gc->colors=gc->bpp<=23?(int)(1u<<((unsigned char)gc->bpp&31u)):16777216;
 gc->pitch=(int)((unsigned)gc->width*(unsigned)gc->bpp)>>3;
 gc->size=(int)((unsigned)gc->width*(unsigned)gc->height*(unsigned)gc->bpp)>>3;
 gc->flags=gc->bpp==16?21u:5u;
 driver=native_gui_fb2_driver_pointer;
 gc->set_palette=driver->set_palette;gc->get_palette=driver->get_palette;
 /* The native producer copies the contiguous physical methods28..84 to GC108..164. */
 gc->write_pixel=(PixelWrite)driver->methods[0];gc->read_pixel=(PixelRead)driver->methods[1];
 gc->opaque116=driver->methods[2];
 gc->put_hline=(__typeof__(gc->put_hline))driver->methods[3];gc->get_hline=(__typeof__(gc->get_hline))driver->methods[4];
 gc->opaque128=driver->methods[5];gc->put_vline=(__typeof__(gc->put_vline))driver->methods[6];gc->get_vline=(__typeof__(gc->get_vline))driver->methods[7];
 gc->blit=(__typeof__(gc->blit))driver->methods[8];gc->put_box=(__typeof__(gc->put_box))driver->methods[9];
 gc->get_box=(__typeof__(gc->get_box))driver->methods[10];gc->put_box_mask=(__typeof__(gc->put_box_mask))driver->methods[11];
 gc->copy_box=(__typeof__(gc->copy_box))driver->methods[12];
 gc->opaque160=driver->methods[13];gc->put_image_area=(__typeof__(gc->put_image_area))driver->methods[14];
 return (SDKGC*)gc;
}
FN(native_gui_gc_Close)
void native_gui_gc_Close(SDKGC *handle)
{
 volatile GC *gc=(volatile GC*)handle;
 if(gc==native_gui_physical_gc)return;
 if(gc->pixels)native_runtime_free((u32)gc->pixels);
 native_runtime_free((u32)gc);
}
FN(native_gui_gc_MapMemGC)
int native_gui_gc_MapMemGC(SDKGC *handle,int width,int height,int planes,int bpp,int pitch,int size,void *pixels)
{
 volatile GC *gc=(volatile GC*)handle;
 gc->width=width;gc->height=height;gc->virtual_width=width;gc->virtual_height=height;
 gc->planes=planes;gc->bpp=bpp;gc->pitch=pitch;gc->size=size;gc->pixels=pixels;return 1;
}
FN(native_gui_gc_AllocateMemGC)
SDKGC *native_gui_gc_AllocateMemGC(SDKGC *handle)
{
 volatile GC *source=(volatile GC*)handle;
 if(!(source->flags&4u))return 0;
 volatile GC *gc=(void*)native_runtime_malloc(168);if(!gc)return 0;
 native_runtime_memcpy((u32)gc,(u32)source,168);gc->flags=(gc->flags|2u)&~1u;gc->pixels=0;return (SDKGC*)gc;
}
FN(native_gui_gc_FreeMemGC)
void native_gui_gc_FreeMemGC(SDKGC *gc){native_runtime_free((u32)gc);}
FN(native_gui_gc_MemGCBoxSize)
int native_gui_gc_MemGCBoxSize(volatile GC *gc,int width,int height,int planes,int bpp,unsigned *size,unsigned *pitch)
{
 if(!planes)planes=gc->planes;if(!bpp)bpp=gc->bpp;
 unsigned row;
 if(planes==4)row=(unsigned)width;
 else if(planes!=1){*pitch=0;*size=0;return 0;}
 else if(bpp==1||bpp==2||bpp==4||bpp==8)row=(unsigned)width;
 else if(bpp==16)row=(unsigned)width*2u;
 else if(bpp==24)row=(unsigned)width*3u;
 else if(bpp==32)row=(unsigned)width*4u;
 else return 0;
 if(planes==4||bpp==1||bpp==2||bpp==4||bpp==8)row=(row+3u)&~3u;*pitch=row;*size=row*(unsigned)height;return 1;
}
FN(native_gui_gal_AllocateGC)
int native_gui_gal_AllocateGC(SDKGC *handle,int width,int height,int depth,SDKGC **output)
{
 volatile GC *source=(volatile GC*)handle;
 (void)depth;int bits=source->bpp;
 volatile GC *gc=(volatile GC*)source->allocate_mem((SDKGC*)source);if(!gc)return -1;
 unsigned size,pitch;
 if(!native_gui_gc_MemGCBoxSize(gc,width,height,0,bits,&size,&pitch)){gc->free_mem((SDKGC*)gc);return -1;}
 void *pixels=(void*)native_runtime_malloc(size);if(!pixels){gc->free_mem((SDKGC*)gc);return -1;}
 native_runtime_memset((u32)pixels,255,size);gc->flags|=32u;
 if(gc->map_mem((SDKGC*)gc,width,height,source->planes,bits,(int)pitch,(int)size,pixels)){
  *output=(SDKGC*)gc;return 0;
 }
 /* Preserve original ownership: custom MapMemGC rejection releases only the GC. */
 gc->free_mem((SDKGC*)gc);return -1;
}
FN(native_gui_gal_FreeGC)
void native_gui_gal_FreeGC(SDKGC *handle)
{volatile GC *gc=(volatile GC*)handle;if(gc->flags&32u)native_runtime_free((u32)gc->pixels);gc->free_mem((SDKGC*)gc);}
FN(native_gui_gal_InitOutput)
int native_gui_gal_InitOutput(void)
{
 native_gui_gal_output=&native_gui_output_template;
 native_gui_physical_gc=(volatile GC*)native_gui_physical_gc_template.open((SDKGC*)&native_gui_physical_gc_template);
 if(!native_gui_physical_gc)return 0;
 volatile GALPrefix *gal=native_gui_gal_output;volatile GC *gc=native_gui_physical_gc;
 gal->physical=(u32)gc;
 /* Native signed divide-by-eight rounding after the first +7. */
 int bytes=(int)((unsigned)gc->bpp+7u);if(bytes<0)bytes=(int)((unsigned)bytes+7u);
 gal->bytes=bytes>>3;gal->bits=gc->bpp;gal->width=gc->width;gal->height=gc->height;gal->colors=gc->colors;gal->grayscale=0;
 for(unsigned n=0;n<17;++n)native_gui_system_pixels[n]=native_gui_gal_MapColor((volatile GC*)native_gui_gal_output->physical,native_gui_color_palette+3*n);
 native_gui_gal_SetColorfulPalette((SDKGC*)native_gui_gal_output->physical);
 gc=native_gui_physical_gc;native_gui_gal_SetClipping((volatile GC*)native_gui_gal_output->physical,0,0,gc->width-1,gc->height-1);
 return 1;
}
