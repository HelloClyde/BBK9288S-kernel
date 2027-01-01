/* SPDX-License-Identifier: Apache-2.0 - GIF memory sub-block and extension input. */
#include "native_gui_gif.h"
#include "native_runtime.h"
FN(native_gui_gif_ReadPalette)
int native_gui_gif_ReadPalette(const u8 **cursor,int count,u8 *planes,int *gray)
{
    for(int i=0;i<count;++i){
        u8 rgb[3];native_runtime_memcpy((u32)rgb,(u32)*cursor,3);*cursor+=3;
        planes[i]=rgb[0];planes[256+i]=rgb[1];planes[512+i]=rgb[2];
    }
    *gray=0;return 0;
}
FN(native_gui_gif_ReadBlock)
int native_gui_gif_ReadBlock(const u8 **cursor,u8 *buffer)
{
    u8 count;native_runtime_memcpy((u32)&count,(u32)*cursor,1);++*cursor;
    native_gui_gif_zero_block=count==0;
    if(count)native_runtime_memcpy((u32)buffer,(u32)*cursor,count);
    *cursor+=count;return count;
}
FN(native_gui_gif_ReadExtension)
int native_gui_gif_ReadExtension(const u8 **cursor,int label,NativeGifState *state)
{
    u8 *buffer=(u8*)native_gui_gif_decoder.extension;
    if(label==0xf9){
        native_gui_gif_ReadBlock(cursor,buffer);
        state->disposal=(buffer[0]>>2)&7;state->user_input=(buffer[0]>>1)&1;
        state->delay=buffer[1]|((unsigned)buffer[2]<<8);
        /* The original keeps the prior index when this flag is absent. */
        if(buffer[0]&1)state->transparent=buffer[3];
    }
    while(native_gui_gif_ReadBlock(cursor,buffer)!=0){}
    return 0;
}

__attribute__((used,aligned(4),section(".bss.native_gui_gif_zero_block")))
__typeof__(native_gui_gif_zero_block) native_gui_gif_zero_block;
_Static_assert(sizeof(native_gui_gif_zero_block)==4,"native_gui_gif_zero_block RAM extent");
