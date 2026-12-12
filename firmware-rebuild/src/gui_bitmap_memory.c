/* SPDX-License-Identifier: Apache-2.0 - original uncompressed in-memory BMP reader. */
#include "native_gui_bitmap_memory.h"
#include "paint_abi.h"
#include "native_runtime.h"
#undef FN
#include "gui_gal_driver_completion.h"
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
typedef struct native_bmp_dib_fields {
    int width,height;unsigned short planes,bits;
    unsigned compression,size,x_pixels,y_pixels,used,important;
} NativeBmpDibFields;
_Static_assert(sizeof(NativeBmpDibFields)==36,"DIB after size word36");
FN(native_gui_bmp_ReadFileHeader)
int native_gui_bmp_ReadFileHeader(const unsigned char *data,NativeBmpFileHeader *header)
{
    native_runtime_memcpy((unsigned)&header->signature,(unsigned)data,2);
    native_runtime_memcpy((unsigned)&header->size,(unsigned)data+2,4);
    native_runtime_memcpy((unsigned)&header->reserved1,(unsigned)data+6,2);
    native_runtime_memcpy((unsigned)&header->reserved2,(unsigned)data+8,2);
    native_runtime_memcpy((unsigned)&header->offset,(unsigned)data+10,4);
    return header->signature==0x4d42?0:-1;
}
FN(native_gui_bmp_ReadInfoHeader)
int native_gui_bmp_ReadInfoHeader(const unsigned char *data,NativeBmpInfo *info)
{
    NativeBmpDibFields input;
    native_runtime_memcpy((unsigned)&input.width,(unsigned)data,4);
    native_runtime_memcpy((unsigned)&input.height,(unsigned)data+4,4);
    native_runtime_memcpy((unsigned)&input.planes,(unsigned)data+8,2);
    native_runtime_memcpy((unsigned)&input.bits,(unsigned)data+10,2);
    native_runtime_memcpy((unsigned)&input.compression,(unsigned)data+12,4);
    native_runtime_memcpy((unsigned)&input.size,(unsigned)data+16,4);
    native_runtime_memcpy((unsigned)&input.x_pixels,(unsigned)data+20,4);
    native_runtime_memcpy((unsigned)&input.y_pixels,(unsigned)data+24,4);
    native_runtime_memcpy((unsigned)&input.used,(unsigned)data+28,4);
    native_runtime_memcpy((unsigned)&input.important,(unsigned)data+32,4);
    info->width=input.width;info->height=input.height;info->bits=input.bits;info->compression=input.compression;return 0;
}
FN(native_gui_bmp_ReadPalette)
int native_gui_bmp_ReadPalette(int count,T_GUI_Rgb *palette,const unsigned char *source,int reserved)
{
    int index=0;
    for(;index<count;++index){
        palette[index].b=*source++;palette[index].g=*source++;palette[index].r=*source++;
        if(reserved)++source;
    }
    return index;
}
FN(native_gui_LoadMyBitmapFromBmpMemory)
int native_gui_LoadMyBitmapFromBmpMemory(const unsigned char *data,T_GUI_MyBitmap *bitmap,T_GUI_Rgb *palette)
{
    NativeBmpFileHeader file;
    if(native_gui_bmp_ReadFileHeader(data,&file))return -1;
    unsigned dib_size;native_runtime_memcpy((unsigned)&dib_size,(unsigned)data+14,4);
    if(dib_size!=40)return -7;
    NativeBmpInfo info;
    if(native_gui_bmp_ReadInfoHeader(data+18,&info))return -7;
    native_gui_bmp_ReadPalette((int)((file.offset-54u)>>2),palette,data+54,1);
    int pitch;native_gui_bitmap_Pitch(info.bits,info.width,&pitch,1);
    unsigned size=(unsigned)pitch*(unsigned)info.height;
    signed char *pixels=(signed char*)native_runtime_malloc(size);if(!pixels)return -6;
    bitmap->bits=pixels;
    if(info.compression){native_runtime_free((unsigned)pixels);return -5;}
    native_runtime_memcpy((unsigned)pixels,(unsigned)data+file.offset,size);
    bitmap->depth=info.bits;bitmap->w=info.width;bitmap->h=info.height;bitmap->flow=2;
    bitmap->pitch=pitch;bitmap->frames=1;bitmap->size=(int)size;return 0;
}
/* Only the needed exact SDK method fields of the active GAL are read here.
 * RGB3 is the original public palette representation; the standard physical
 * 2bpp GetPalette callback is a genuine no-op, as in the native implementation.
 */
typedef struct native_bitmap_memory_output {
    unsigned physical;int bytes,bits,width,height,colors,grayscale;
    unsigned unused28;
    int (*bits_fn)(SDKGC*);
    unsigned unused36[2];
    int (*colors_fn)(SDKGC*);
    unsigned unused48[15];
    int (*get_palette)(SDKGC*,int,int,GCColor*);
} BitmapMemoryOutput;
_Static_assert(__builtin_offsetof(BitmapMemoryOutput,bits_fn)==32&&__builtin_offsetof(BitmapMemoryOutput,colors_fn)==44&&__builtin_offsetof(BitmapMemoryOutput,get_palette)==108,"actual GAL BMP input slots");
FN(native_gui_LoadBitmapFromBmpMemory)
int native_gui_LoadBitmapFromBmpMemory(int handle,T_GUI_Bitmap *bitmap,const unsigned char *data)
{
    T_GUI_Rgb palette[256];native_runtime_memset((unsigned)palette,0,768);
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    volatile BitmapMemoryOutput *gal=(volatile BitmapMemoryOutput*)native_gui_gal_output;
    SDKGC *gc=(SDKGC*)dc->gc;T_GUI_MyBitmap source;
    source.bits=0;source.frames=1;source.transparent=-1;source.depth=gal->bits_fn(gc);
    if(source.depth<=8)for(unsigned i=0;i<(unsigned)gal->colors_fn(gc);++i)
        gal->get_palette(gc,(int)i,1,(GCColor*)(void*)&palette[i]);
    source.rgb_order=1;source.flags=gal->grayscale?1:0;
    int answer=native_gui_LoadMyBitmapFromBmpMemory(data,&source,palette);
    if(!answer)answer=native_gui_ExpandMyBitmap(handle,&source,palette,bitmap);
    native_runtime_free((unsigned)source.bits);return answer;
}
