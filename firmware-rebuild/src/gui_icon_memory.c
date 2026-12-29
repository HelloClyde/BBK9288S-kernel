/* SPDX-License-Identifier: Apache-2.0
 * SDK icon directory reader and expansion of the two bottom-up masks.
 */
#include "dc_abi.h"
#include "native_runtime.h"
#include "native_gui_bitmap_expand.h"
#include "native_gui_image_stream.h"

/* Same four words consumed by DrawIcon. */
#include "native_gui_stock_images.h"

INLINE int icon_stride(int width,int depth)
{
    int row=width>>(depth==1 ? 3 : 1);
    return (row+3)&~3;
}

FN(native_gui_CreateIcon)
int native_gui_CreateIcon(int hdc,int width,int height,const signed char *and_bits,
                          const signed char *xor_bits,int depth)
{
    volatile DC *dc=screen_if_zero((volatile DC*)(u32)hdc);
    int bytes=native_gui_gal_output->bytes_fn((volatile struct raster_gc*)dc->gc);
    if((width|height)&15)return 0;

    volatile NativeIcon *icon=(volatile NativeIcon*)native_runtime_malloc(sizeof(NativeIcon));
    if(!icon)return 0;
    u32 size=(u32)width*(u32)height*(u32)bytes;
    icon->and_bits=(void*)native_runtime_malloc(size);
    if(!icon->and_bits)goto failed;
    icon->xor_bits=(void*)native_runtime_malloc(size);
    if(!icon->xor_bits){
        native_runtime_free((u32)icon->and_bits);
        goto failed;
    }

    icon->width=width;
    icon->height=height;
    /* Other depths return the allocated record with untouched mask storage. */
    if(depth==1 || depth==4){
        int mono=icon_stride(width,1);
        native_gui_ExpandMonoBitmap(hdc,width,height,and_bits,2,mono,icon->and_bits,-1,0);
        if(depth==1)
            native_gui_ExpandMonoBitmap(hdc,width,height,xor_bits,2,mono,icon->xor_bits,-1,0);
        else
            native_gui_Expand16CBitmap(hdc,width,height,xor_bits,2,icon_stride(width,4),icon->xor_bits,0);
    }
    return (int)(u32)icon;
failed:
    native_runtime_free((u32)icon);
    return 0;
}

INLINE int icon_read_short(u32 temp,u32 address)
{
    native_runtime_memcpy(temp,address,2);
    return *(volatile short*)temp;
}

INLINE int icon_read_byte(u32 temp,u32 address)
{
    native_runtime_memcpy(temp,address,1);
    return *(volatile u8*)temp;
}

FN(native_gui_LoadIconFromMemory)
int native_gui_LoadIconFromMemory(int hdc,const signed char *data,int which)
{
    /* Keep the factory scratch allocations and unaligned input copies. */
    u32 half=native_runtime_malloc(2);
    if(!half)return 0;
    u32 byte=native_runtime_malloc(1);
    if(!byte)goto free_half;
    u32 base=(u32)data;
    if(icon_read_short(half,base+offsetof(struct GuiIconDirectory,type))!=1)goto invalid;
    int count=icon_read_short(half,base+offsetof(struct GuiIconDirectory,count));
    if(which>=count)which=count-1;
    if(which<0)which=0;

    /* The ROM has two images per directory. External data can have
     * more. Use unsigned arithmetic instead of indexing entries[2]. */
    u32 entry=base+offsetof(struct GuiIconDirectory,entries)+
              sizeof(struct GuiIconDirEntry)*(u32)which;
    int width=icon_read_byte(byte,entry+offsetof(struct GuiIconDirEntry,width));
    int height=icon_read_byte(byte,entry+offsetof(struct GuiIconDirEntry,height));
    if((width|height)&15)goto invalid;
    int colors=icon_read_byte(byte,entry+offsetof(struct GuiIconDirEntry,colors));
    if(colors!=2 && colors!=16)goto invalid;
    native_runtime_memcpy(half,entry+offsetof(struct GuiIconDirEntry,planes),2);
    if(icon_read_short(half,entry+offsetof(struct GuiIconDirEntry,bit_count))>4)goto invalid;

    /* Size and DIB dimensions are copied but the directory supplies w/h. */
    u32 size,offset,dib_width,dib_height;
    native_runtime_memcpy((u32)&size,entry+offsetof(struct GuiIconDirEntry,length),4);
    native_runtime_memcpy((u32)&offset,entry+offsetof(struct GuiIconDirEntry,offset),4);
    u32 dib=base+offset;
    native_runtime_memcpy((u32)&dib_width,dib+offsetof(struct GuiDibHeader,width),4);
    native_runtime_memcpy((u32)&dib_height,dib+offsetof(struct GuiDibHeader,height),4);
    if(icon_read_short(half,dib+offsetof(struct GuiDibHeader,planes))!=1)goto invalid;
    int depth=icon_read_short(half,dib+offsetof(struct GuiDibHeader,bits));
    if(depth>4)goto invalid;

    u32 xor_size=(u32)icon_stride(width,depth)*(u32)height;
    u32 total=xor_size+(u32)icon_stride(width,1)*(u32)height;
    u32 pixels=dib+sizeof(struct GuiDibHeader)+(4u<<((u32)depth&31));
    u32 masks=native_runtime_malloc(total);
    if(!masks)goto invalid;
    native_runtime_memcpy(masks,pixels,total);
    native_runtime_free(byte);
    native_runtime_free(half);
    int icon=native_gui_CreateIcon(hdc,width,height,(const signed char*)(masks+xor_size),
                                   (const signed char*)masks,depth);
    native_runtime_free(masks);
    return icon;
invalid:
    native_runtime_free(byte);
free_half:
    native_runtime_free(half);
    return 0;
}

