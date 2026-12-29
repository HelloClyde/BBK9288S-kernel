/* SPDX-License-Identifier: Apache-2.0
 * Original memory BMP writer. The public buffer size describes the image
 * rows only. The complete allocation also includes the file/DIB headers
 * and (for indexed output) the BGR palette.
 */
#include "native_gui_bitmap_memory.h"
#include "native_gui_image_stream.h"
#include "raster_pixel.h"
#undef FN
#include "dc_abi.h"
#include "native_runtime.h"
#include "native_runtime_bytes.h"

#ifndef GUI_BITMAP_EXPAND_USE_SDK_TYPES
typedef struct T_GUI_BmpBuffer {u8 *pArray;u32 ImageSize;} T_GUI_BmpBuffer;
#endif
_Static_assert(sizeof(T_GUI_BmpBuffer)==8 && offsetof(T_GUI_BmpBuffer,ImageSize)==4,"BMP SDK buffer");

FN(native_gui_bmp_Pack1Row)
void native_gui_bmp_Pack1Row(const u8 *source,u8 *row,int width)
{
    for(int x=0;x<width;++x){
        u8 mask=(u8)(128u>>(x&7));
        if(source[x])row[x>>3]|=mask;
        else row[x>>3]&=(u8)~mask;
    }
}

FN(native_gui_bmp_Pack2Row)
void native_gui_bmp_Pack2Row(const u8 *source,u8 *row,int width)
{
    for(int x=0;x<width;++x){
        unsigned shift=6-2*(x&3);
        u8 value=(u8)((source[x]&3)<<shift);
        if((x&3)==0)row[x>>2]=value;
        else row[x>>2]|=value;
    }
}

FN(native_gui_bmp_Pack4Row)
void native_gui_bmp_Pack4Row(const u8 *source,u8 *row,int width)
{
    for(int x=0;x<width;++x){
        if(!(x&1))row[x>>1]=(u8)(source[x]<<4);
        else row[x>>1]|=source[x]&15;
    }
}

FN(native_gui_bmp_PackTrueColorRow)
void native_gui_bmp_PackTrueColorRow(const u8 *source,u8 *row,int width,int step,int depth)
{
    /* Factory fetches a whole word at each step. For unsupported depths
     * the RGB scratch bytes are left untouched, even on the first pixel. */
    volatile u32 scratch;
    for(int x=0;x<width;++x){
        u32 pixel=*(const volatile u32*)source;
        if(depth==15){
            row[0]=((pixel&31)<<3)|7;
            row[1]=((pixel&0x03e0)>>2)|7;
            row[2]=((pixel&0x7c00)>>7)|7;
        }else if(depth==16){
            row[0]=((pixel&31)<<3)|7;
            row[1]=((pixel&0x07e0)>>3)|3;
            row[2]=((pixel&0xf800)>>8)|7;
        }else if(depth==24 || depth==32){
            row[0]=(u8)pixel;
            row[1]=(u8)(pixel>>8);
            row[2]=(u8)(pixel>>16);
        }else{
            u32 rgb=scratch;
            row[0]=(u8)(rgb>>16);
            row[1]=(u8)(rgb>>8);
            row[2]=(u8)rgb;
        }
        source=(const u8*)((u32)source+(u32)step);
        row+=3;
    }
}

typedef struct {
    u32 header_size;
    int width,height;
    unsigned short planes,depth;
    u32 compression,image_size,x_pixels,y_pixels,used,important;
} OutputDib;
typedef struct {
    OutputDib dib;
    u8 bgr[4][4];
    u32 reserved[4];
} BmpWriterFrame;
_Static_assert(sizeof(OutputDib)==sizeof(struct GuiDibHeader) && sizeof(BmpWriterFrame)==72,"native BMP header storage");

/* NativeBmpFileHeader has two bytes of alignment after its signature.
 * Copy each field in stream order, omitting only that in-memory gap. */
static u32 bmp_headers(u32 output,const NativeBmpFileHeader *file,const BmpWriterFrame *frame)
{
    const OutputDib *dib=&frame->dib;
#define APPEND(field) do {native_runtime_memcpy(output,(u32)&(field),sizeof(field));output+=sizeof(field);} while(0)
    APPEND(file->signature);
    APPEND(file->size);
    APPEND(file->reserved1);
    APPEND(file->reserved2);
    APPEND(file->offset);
    APPEND(dib->header_size);
    APPEND(dib->width);
    APPEND(dib->height);
    APPEND(dib->planes);
    APPEND(dib->depth);
    APPEND(dib->compression);
    APPEND(dib->image_size);
    APPEND(dib->x_pixels);
    APPEND(dib->y_pixels);
    APPEND(dib->used);
    APPEND(dib->important);
#undef APPEND
    return output;
}

FN(native_gui_SaveBmpMemoryFromMyBitmap)
int native_gui_SaveBmpMemoryFromMyBitmap(T_GUI_BmpBuffer *buffer,T_GUI_MyBitmap *bitmap,T_GUI_Rgb *palette)
{
    BmpWriterFrame frame;
    NativeBmpFileHeader file;
    native_runtime_memset((u32)&file,0,sizeof file);
    file.signature=0x4d42;
    native_runtime_memset((u32)&frame.dib,0,sizeof frame.dib);
    frame.dib.header_size=sizeof frame.dib;
    frame.dib.width=bitmap->w;
    frame.dib.height=bitmap->h;
    frame.dib.planes=1;
    u32 width=(u32)bitmap->w;
    int depth=bitmap->depth;
    int step=(depth==15 || depth==16)?2:depth==24?3:depth==32?4:1;
    int colors=0,slot=0;
    u32 pitch;
    switch(depth){
    case 1:pitch=(width+7)>>3;colors=2;slot=0;break;
    case 2:pitch=(width+3)>>2;colors=4;slot=1;break;
    case 4:pitch=(width+1)>>1;colors=16;slot=2;break;
    case 8:pitch=width;colors=256;slot=3;break;
    default:pitch=width*3;break;
    }
    pitch=(pitch+3)&~3u;
    u8 *row=(u8*)native_runtime_malloc(pitch);
    if(!row)return -6;
    native_runtime_memset((u32)row,0,pitch);
    u32 offset=sizeof(struct NativeBmpStream)+4u*(u32)colors;
    frame.dib.image_size=pitch*(u32)frame.dib.height;
    buffer->pArray=(u8*)native_runtime_malloc(offset+frame.dib.image_size);
    /* A failed second allocation retains the first one in the factory. */
    if(!buffer->pArray)return -6;

    file.offset=offset;
    file.size=offset+frame.dib.image_size;
    frame.dib.depth=colors?(unsigned short)depth:24;
    frame.dib.used=frame.dib.important=(u32)colors;
    u32 out=bmp_headers((u32)buffer->pArray,&file,&frame);
    for(int i=0;i<colors;++i){
        /* Each indexed branch owns a separate uninitialized fourth byte. */
        u8 *entry=frame.bgr[slot];
        entry[2]=palette[i].r;
        entry[0]=palette[i].b;
        entry[1]=palette[i].g;
        native_runtime_memcpy(out,(u32)entry,4);
        out+=4;
    }
    /* Input rows are tightly packed. The SDK pitch and flow are ignored. */
    for(int y=sub32(bitmap->h,1);y>=0;--y){
        int w=bitmap->w;
        const u8 *input=(const u8*)((u32)bitmap->bits+(u32)y*(u32)w*(u32)step);
        switch(depth){
        case 1:native_gui_bmp_Pack1Row(input,row,w);break;
        case 2:native_gui_bmp_Pack2Row(input,row,w);break;
        case 4:native_gui_bmp_Pack4Row(input,row,w);break;
        case 8:native_runtime_memcpy((u32)row,(u32)input,(u32)w);break;
        default:native_gui_bmp_PackTrueColorRow(input,row,w,step,bitmap->depth);break;
        }
        native_runtime_memcpy(out,(u32)row,pitch);
        out+=pitch;
    }
    native_runtime_free((u32)row);
    buffer->ImageSize=frame.dib.image_size;
    return 0;
}

INLINE volatile GALPrefix *bmp_output(void)
{
    return native_gui_gal_output;
}

typedef struct {
    T_GUI_MyBitmap bitmap;
    T_GUI_Rgb palette[256];
    GCColor entries[256];
    /* Preserve the native palette position even though this function now
     * saves two fewer registers. The device palette callback can be a no-op. */
    u32 register_space[2];
} BmpSourceFrame;
_Static_assert(sizeof(BmpSourceFrame)==1848 && offsetof(BmpSourceFrame,entries)==816,"source palette frame");

INLINE void bmp_palette(volatile DC *dc,BmpSourceFrame *frame)
{
    int depth=bmp_output()->bits_fn((SDKGC*)dc->gc);
    int colors=depth==1?2:depth==2?4:depth==4?16:depth==8?256:0;
    if(colors){
        /* The physical GetPalette may leave its destination untouched.
         * Only the separate packed RGB array was cleared above. */
        bmp_output()->get_palette((SDKGC*)dc->gc,0,colors,frame->entries);
        for(int i=0;i<colors;++i){
            const u8 *color=(const u8*)&frame->entries[i];
            frame->palette[i].r=color[0];
            frame->palette[i].g=color[1];
            frame->palette[i].b=color[2];
        }
    }
}
static __attribute__((noinline)) void bmp_source(BmpSourceFrame *frame,int hdc,T_GUI_Bitmap *source)
{
    native_runtime_memset((u32)frame->palette,0,768);
    volatile DC *dc=screen_if_zero((volatile DC*)(u32)hdc);
    bmp_palette(dc,frame);
    frame->bitmap.depth=bmp_output()->bits_fn((SDKGC*)dc->gc);
    frame->bitmap.w=source->wWidth;
    frame->bitmap.h=source->wHeight;
    int bytes=bmp_output()->bytes_fn((volatile GC*)dc->gc);
    frame->bitmap.size=(int)((u32)frame->bitmap.w*(u32)frame->bitmap.h*(u32)bytes);
    frame->bitmap.bits=source->vpBits;
}
FN(native_gui_SaveBmpMemoryFromBitmap)
int native_gui_SaveBmpMemoryFromBitmap(int hdc,T_GUI_Bitmap *source,T_GUI_BmpBuffer *buffer)
{
    BmpSourceFrame frame;
    bmp_source(&frame,hdc,source);
    int status=native_gui_SaveBmpMemoryFromMyBitmap(buffer,&frame.bitmap,frame.palette);
    if(status)native_runtime_free((u32)buffer->pArray);
    return status;
}

