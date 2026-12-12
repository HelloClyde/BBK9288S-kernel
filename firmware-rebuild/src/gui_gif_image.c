/* SPDX-License-Identifier: Apache-2.0 - indexed frame decode/interlace order. */
#include "native_gui_gif.h"
#include "native_runtime.h"
FN(native_gui_gif_ReadImage)
int native_gui_gif_ReadImage(const u8 **cursor,T_GUI_MyBitmap *bitmap,T_GUI_Rgb *palette,int width,int height,int colors,const u8 *planes,int gray,int interlaced,int ignore)
{
    (void)gray;
    signed char size;native_runtime_memcpy((u32)&size,(u32)*cursor,1);++*cursor;
    if(native_gui_gif_LZWByte(cursor,1,size)<0)return 0;
    if(ignore){while(native_gui_gif_LZWByte(cursor,0,size)>=0){}return 0;}
    bitmap->w=width;bitmap->h=height;bitmap->frames=1;bitmap->depth=8;
    native_gui_bitmap_Pitch(8,width,&bitmap->pitch,1);
    bitmap->bits=(signed char*)native_runtime_malloc((u32)bitmap->pitch*(u32)height);
    if(!bitmap->bits)return 0;
    for(int i=0;i<colors;++i){palette[i].r=planes[i];palette[i].g=planes[256+i];palette[i].b=planes[512+i];}
    int x=0,y=0,pass=0,value;
    while((value=native_gui_gif_LZWByte(cursor,0,size))>=0){
        *(u8*)((u32)bitmap->bits+(u32)y*(u32)bitmap->pitch+(u32)x)=(u8)value;
        if(++x==width){
            x=0;
            if(interlaced){
                if(pass==0||pass==1)y+=8;
                else if(pass==2)y+=4;
                else if(pass==3)y+=2;
                if(y>=height){
                    ++pass;
                    if(pass==1)y=4;
                    else if(pass==2)y=2;
                    else if(pass==3)y=1;
                    else return 1;
                }
            }else ++y;
        }
        if(y>=height)return 1;
    }
    /* The factory accepts an early terminal decoder result after allocation. */
    return 1;
}
