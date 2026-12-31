/* SPDX-License-Identifier: Apache-2.0
 * Direct methods on the native T_GAL_Output, including the asymmetric
 * triplet order and the fixed first-word cursor during 32-bit unpacking. */
#include "raster_pixel.h"
#include "native_gui_pixel.h"

_Static_assert(__builtin_offsetof(GC,background)==36,"GC background offset");
_Static_assert(__builtin_offsetof(GC,bpp)==20,"GC bit depth offset");
_Static_assert(sizeof(GCColor)==4,"color stride");
int native_gui_gal_BytesPerPixel(volatile GC *);

FN(native_gui_gal_GetBgColor)
int native_gui_gal_GetBgColor(SDKGC *handle,unsigned *color)
{
    *color=((volatile GC *)handle)->background;
    return 0;
}

FN(native_gui_gal_SetBgColor)
int native_gui_gal_SetBgColor(SDKGC *handle,unsigned color)
{
    ((volatile GC *)handle)->background=color;
    return 0;
}

FN(native_gui_gal_PackColors)
int native_gui_gal_PackColors(SDKGC *handle,void *buffer,GCColor *colors,int length)
{
    volatile GC *gc=(volatile GC *)handle;
    volatile u8 *bytes=buffer;
    volatile unsigned short *halfwords=buffer;
    volatile unsigned *words=buffer;
    for(int i=0;i<length;i++){
        unsigned pixel=native_gui_gal_MapColor(gc,(const volatile u8 *)&colors[i]);
        int size=native_gui_gal_BytesPerPixel(gc);
        if(size==1)*bytes++=(u8)pixel;
        else if(size==2)*halfwords++=(unsigned short)pixel;
        else if(size==3){
            *bytes++=(u8)pixel;
            *bytes++=(u8)(pixel>>8);
            *bytes++=(u8)(pixel>>16);
        }else if(size==4)*words++=pixel;
    }
    return 0;
}

FN(native_gui_gal_UnpackPixels)
int native_gui_gal_UnpackPixels(SDKGC *handle,void *buffer,GCColor *colors,int length)
{
    volatile GC *gc=(volatile GC *)handle;
    const volatile u8 *bytes=buffer;
    const volatile unsigned short *halfwords=buffer;
    unsigned pixel=0;
    for(int i=0;i<length;i++){
        int size=native_gui_gal_BytesPerPixel(gc);
        if(size==1)pixel=*bytes++;
        else if(size==2)pixel=*halfwords++;
        else if(size==3){
            pixel=*bytes++;
            pixel=(pixel<<8)|*bytes++;
            pixel=(pixel<<8)|*bytes++;
        }else if(size==4){
            /* ROM reloads the same stack slot without incrementing it. */
            pixel=*(const volatile unsigned *)buffer;
        }
        native_gui_gal_UnmapPixel(gc,pixel,(volatile u8 *)&colors[i]);
    }
    return 0;
}

FN(native_gui_gal_BoxSize)
unsigned native_gui_gal_BoxSize(SDKGC *handle,int width,int height)
{
    if(width<=0 || height<=0)return ~0u;
    return (unsigned)width*(unsigned)height*(unsigned)((volatile GC *)handle)->bpp;
}
