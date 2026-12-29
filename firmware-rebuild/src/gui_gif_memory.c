/* SPDX-License-Identifier: Apache-2.0
 * The three public memory GIF APIs use process-wide stream metadata.
 * This storage is separate from the timer-driven GIF control's instance.
 */
#include "native_gui_gif.h"
#undef FN
#include "dc_abi.h"
#include "native_runtime.h"

typedef struct {
    int width,height;
    u8 planes[768];
    int colors,resolution,background,aspect,gray;
} GifScreen;
typedef struct {
    int transparent,delay,user_input,disposal;
} GifExtension;
_Static_assert(offsetof(GifScreen,planes)==8 && offsetof(GifScreen,colors)==776 &&
               offsetof(GifScreen,gray)==792 && sizeof(GifExtension)==16,"GIF global offsets");
/* Shared between all memory GIF streams. Leave the adjacent
 * storage at 0x022a417c out of these two records. */
__attribute__((used,aligned(4),section(".bss.native_gui_gif_memory_screen")))
volatile GifScreen native_gui_gif_memory_screen;
__attribute__((used,aligned(4),section(".bss.native_gui_gif_memory_gce")))
volatile GifExtension native_gui_gif_memory_gce;
__attribute__((used,aligned(4),section(".bss.native_gui_gif_subblock")))
u8 native_gui_gif_subblock[256];
_Static_assert(sizeof(GifScreen)==796 && sizeof(native_gui_gif_subblock)==256,
               "memory GIF storage");

INLINE volatile GALPrefix *gif_output(void)
{
    return native_gui_gal_output;
}

FN(native_gui_gif_ReadMemoryExtension)
int native_gui_gif_ReadMemoryExtension(const u8 **cursor,int label)
{
    /* The 256-byte sub-block here precedes the decoder's private buffer. */
    u8 *buffer=native_gui_gif_subblock;
    if(label==0xf9){
        native_gui_gif_ReadBlock(cursor,buffer);
        native_gui_gif_memory_gce.disposal=(buffer[0]>>2)&7;
        native_gui_gif_memory_gce.user_input=(buffer[0]>>1)&1;
        native_gui_gif_memory_gce.delay=buffer[1]|(buffer[2]<<8);
        if(buffer[0]&1)native_gui_gif_memory_gce.transparent=buffer[3];
    }
    while(native_gui_gif_ReadBlock(cursor,buffer)!=0){}
    return 0;
}

INLINE int gif_word(const u8 *p)
{
    return p[0]|(p[1]<<8);
}

INLINE void gif_read(const u8 **cursor,u8 *out,unsigned size)
{
    native_runtime_memcpy((u32)out,(u32)*cursor,size);
    *cursor+=size;
}

static int gif_header(const u8 **cursor)
{
    u8 header[7],version[4];
    gif_read(cursor,header,6);
    if(native_runtime_strncmp((u32)header,(u32)"GIF",3))return -1;
    native_runtime_strncpy((u32)version,(u32)(header+3),3);
    version[3]=0;
    if(native_runtime_strcmp((u32)version,(u32)"87a") &&
       native_runtime_strcmp((u32)version,(u32)"89a"))return -5;
    native_gui_gif_memory_gce.transparent=-1;
    native_gui_gif_memory_gce.delay=-1;
    native_gui_gif_memory_gce.user_input=-1;
    native_gui_gif_memory_gce.disposal=0;

    gif_read(cursor,header,7);
    native_gui_gif_memory_screen.width=gif_word(header);
    native_gui_gif_memory_screen.height=gif_word(header+2);
    unsigned packed=header[4];
    int colors=2<<(packed&7);
    native_gui_gif_memory_screen.colors=colors;
    native_gui_gif_memory_screen.resolution=((packed&0x70)>>3)+1;
    native_gui_gif_memory_screen.background=header[5];
    native_gui_gif_memory_screen.aspect=header[6];
    if((packed&0x80) &&
       native_gui_gif_ReadPalette(cursor,colors,(u8*)native_gui_gif_memory_screen.planes,(int*)&native_gui_gif_memory_screen.gray))
        return -7;
    return 0;
}

typedef struct {
    u8 desc[9],planes[768];
    int gray;
} GifDescriptor;

static int gif_descriptor(const u8 **cursor,T_GUI_MyBitmap *bitmap,T_GUI_Rgb *palette,
                          int ignore,GifDescriptor *work)
{
    u8 *desc=work->desc,*planes=work->planes;
    int colors,gray;
    const u8 *selected;
    gif_read(cursor,desc,9);
    if(desc[8]&0x80){
        colors=2<<(desc[8]&7);
        if(native_gui_gif_ReadPalette(cursor,colors,planes,&work->gray))return -7;
        gray=work->gray;
        selected=planes;
    }else{
        colors=native_gui_gif_memory_screen.colors;
        selected=(const u8*)native_gui_gif_memory_screen.planes;
        gray=native_gui_gif_memory_screen.gray;
    }
    return native_gui_gif_ReadImage(cursor,bitmap,palette,gif_word(desc+4),gif_word(desc+6),
                                    colors,selected,gray,(desc[8]>>6)&1,ignore);
}

FN(native_gui_LoadMyBitmapFromGifMemory)
int native_gui_LoadMyBitmapFromGifMemory(const u8 *data,T_GUI_MyBitmap *bitmap,T_GUI_Rgb *palette)
{
    const u8 *cursor=data;
    int status=gif_header(&cursor);
    if(status)return status;
    GifDescriptor work;
    int frames=0;
    for(;;){
        u8 marker;
        gif_read(&cursor,&marker,1);
        /* The factory does not terminate at a trailer after a failed
         * first image. Preserve that stream contract for reconstruction. */
        if(marker==0x3b && frames<1)return -7;
        if(marker==0x21){
            gif_read(&cursor,&marker,1);
            native_gui_gif_ReadMemoryExtension(&cursor,marker);
        }else if(marker==0x2c){
            frames=add32(frames,1);
            status=gif_descriptor(&cursor,bitmap,palette,frames!=1,&work);
            if(status==-7)return -7;
            if(status){
                if(native_gui_gif_memory_gce.transparent>0)bitmap->transparent=native_gui_gif_memory_gce.transparent;
                return 0;
            }
        }
    }
}

/* One extra byte for a final GAL RGBA write at RGB index 255. Only fields
 * set by the two callers are initialized. In particular flow and size retain
 * their automatic storage contents, as they do in the original stack frame. */
static void gif_prepare(int hdc,T_GUI_MyBitmap *bitmap,u8 *palette_bytes)
{
    volatile DC *dc=screen_if_zero((volatile DC*)(u32)hdc);
    bitmap->bits=0;
    bitmap->frames=1;
    bitmap->transparent=-1;
    bitmap->depth=gif_output()->bits_fn((SDKGC*)dc->gc);
    if(bitmap->depth<=8){
        for(int i=0;i<gif_output()->colors_fn((SDKGC*)dc->gc);++i)
            gif_output()->get_palette((SDKGC*)dc->gc,i,1,(GCColor*)(palette_bytes+3*i));
    }
    bitmap->rgb_order=1;
    bitmap->flags=gif_output()->grayscale?1:0;
}

/* Keep the factory automatic storage position for MyBitmap.flow. A stale
 * value of 2 reverses the scan order. The C33 probe checks the word at
 * entry SP - 816 for a load and SP - 1656 for dynamic playback. */
typedef struct {
    T_GUI_MyBitmap bitmap;
    u8 palette_bytes[769];
    u8 reserved[7]; /* remaining argument spill area */
} GifLoadFrame;
typedef struct {
    T_GUI_MyBitmap bitmap;
    T_GUI_Bitmap expanded;
    u8 palette_bytes[769];
    GifDescriptor work;
    const u8 *cursor;
    u8 marker;
    u8 reserved[27]; /* remaining native version, counter, and argument slots */
} GifDynamicFrame;
_Static_assert(sizeof(GifLoadFrame)==824 && sizeof(GifDynamicFrame)==1664,"GIF stack objects");

FN(native_gui_LoadBitmapFromGifMemory)
int native_gui_LoadBitmapFromGifMemory(int hdc,T_GUI_Bitmap *output,const u8 *data)
{
    GifLoadFrame frame;
    T_GUI_Rgb *palette=(T_GUI_Rgb*)frame.palette_bytes;
    gif_prepare(hdc,&frame.bitmap,frame.palette_bytes);
    int status=native_gui_LoadMyBitmapFromGifMemory(data,&frame.bitmap,palette);
    if(!status)status=native_gui_ExpandMyBitmap(hdc,&frame.bitmap,palette,output);
    native_runtime_free((u32)frame.bitmap.bits);
    return status;
}

FN(native_gui_ShowDynamicGifMemory)
int native_gui_ShowDynamicGifMemory(int hdc,int x,int y,int width,int height,const u8 *data,int wait)
{
    GifDynamicFrame frame;
    T_GUI_Rgb *palette=(T_GUI_Rgb*)frame.palette_bytes;
    gif_prepare(hdc,&frame.bitmap,frame.palette_bytes);
    frame.cursor=data;
    int status=gif_header(&frame.cursor);
    if(status)return status;
    for(int remaining=500;remaining;--remaining){
        gif_read(&frame.cursor,&frame.marker,1);
        if(frame.marker==0x3b)return 0;
        if(frame.marker==0x21){
            gif_read(&frame.cursor,&frame.marker,1);
            native_gui_gif_ReadMemoryExtension(&frame.cursor,frame.marker);
            continue;
        }
        if(frame.marker!=0x2c)continue;
        /* A zero image result does not short-circuit the dynamic API. */
        if(gif_descriptor(&frame.cursor,&frame.bitmap,palette,0,&frame.work)==-7)return -7;
        if(native_gui_gif_memory_gce.transparent>0)frame.bitmap.transparent=native_gui_gif_memory_gce.transparent;
        status=native_gui_ExpandMyBitmap(hdc,&frame.bitmap,palette,&frame.expanded);
        native_runtime_free((u32)frame.bitmap.bits);
        if(status){
            native_runtime_free((u32)frame.expanded.vpBits);
            return status;
        }
        /* Busy loop is driven by the call argument, not the GCE delay. */
        int limit=(int)(1000u*(u32)wait);
        for(volatile int tick=0;tick<limit;++tick){}
        frame.expanded.uwTransparent=0xffffffffu;
        native_gui_FillBoxWithBitmap(hdc,x,y,width,height,&frame.expanded);
        native_runtime_free((u32)frame.expanded.vpBits);
    }
    return 0;
}

