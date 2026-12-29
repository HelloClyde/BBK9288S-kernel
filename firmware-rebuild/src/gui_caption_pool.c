/* SPDX-License-Identifier: Apache-2.0
 * Factory caption bitmap pools and fallback allocation; pure C policy.
 * Isolated next-family draft. Invalid-pointer hangs are not silently fixed.
 */
#include "native_gui_rom_views.h"
#include "native_subsystems.h"
#define FN(n) __attribute__((section(".c_" #n)))
extern volatile native_addr32 native_gui_caption_pool_bases[6];
extern volatile native_u32 native_gui_caption_bitmap_offsets[5];
extern volatile native_u8 native_gui_caption_bitmaps[31];
extern native_addr32 native_runtime_malloc(unsigned);
extern void native_runtime_free(native_addr32);

FN(native_gui_caption_pool_init)
unsigned native_gui_caption_pool_init(void)
{
    native_gui_caption_pool_bases[0]=native_runtime_malloc(0xa00);
    if(!native_gui_caption_pool_bases[0])return 0;
    for(unsigned i=1;i<=5;++i)
        native_gui_caption_pool_bases[i]=native_gui_caption_pool_bases[0]+i*512;
    volatile native_u8 *bits=native_gui_caption_bitmaps;
    unsigned offset=0;
    for(unsigned i=0;i<5;++i){
        unsigned bytes=1u<<i;
        for(unsigned j=0;j<bytes;++j)bits[j]=255;
        bits+=bytes;native_gui_caption_bitmap_offsets[i]=offset;offset+=bytes;
    }
    return 1;
}
FN(native_gui_caption_pool_terminate)
void native_gui_caption_pool_terminate(void)
{
    native_runtime_free(native_gui_caption_pool_bases[0]);
}
FN(native_gui_caption_alloc)
native_addr32 native_gui_caption_alloc(int length)
{
    if(length<0)return 0;
    if(!length)return (native_addr32)GUI_EMPTY_ALLOCATION;
    if(length<=63){
        unsigned value=(unsigned)length,bits=0;
        do{++bits;value>>=1;}while(value);
        if(bits==1)bits=2;
        unsigned stride=1u<<bits,index=6-bits;
        native_addr32 block=native_gui_caption_pool_bases[index];
        volatile native_u8 *bitmap=native_gui_caption_bitmaps+native_gui_caption_bitmap_offsets[index];
        for(unsigned byte=0;byte<(1u<<index);++byte,++bitmap){
            int available=(signed char)*bitmap;
            for(unsigned bit=0;bit<8;++bit){
                unsigned mask=128u>>bit;
                if(available&(int)mask){
                    *bitmap=(native_u8)(*bitmap&~mask);return block;
                }
                block+=stride;
            }
        }
    }
    return native_runtime_malloc((unsigned)length+1u);
}
FN(native_gui_caption_free)
void native_gui_caption_free(native_addr32 text)
{
    /* The original reads text before classifying ownership; NULL is not a
     * supported no-op. Empty first bytes skip both bitmap and heap release. */
    if(!*(volatile signed char *)text)return;
    if(text>=native_gui_caption_pool_bases[5] || text<native_gui_caption_pool_bases[0]){
        native_runtime_free(text);return;
    }
    unsigned index=0;
    while(text>=native_gui_caption_pool_bases[index+1])++index;
    unsigned stride=1u<<(6-index),block_index=0;
    native_addr32 block=native_gui_caption_pool_bases[index];
    while(block!=text){block+=stride;++block_index;}
    volatile native_u8 *bitmap=native_gui_caption_bitmaps+
        native_gui_caption_bitmap_offsets[index]+(block_index>>3);
    *bitmap=(native_u8)(*bitmap|(128u>>(block_index&7)));
}

/* Existing GUI initialization owns all writes, including cold startup. */
__attribute__((used,aligned(4),section(".bss.native_gui_caption_bitmaps")))
__typeof__(native_gui_caption_bitmaps) native_gui_caption_bitmaps;
_Static_assert(sizeof(native_gui_caption_bitmaps)==31,"native_gui_caption_bitmaps RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_caption_bitmap_offsets")))
__typeof__(native_gui_caption_bitmap_offsets) native_gui_caption_bitmap_offsets;
_Static_assert(sizeof(native_gui_caption_bitmap_offsets)==20,"native_gui_caption_bitmap_offsets RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_caption_pool_bases")))
__typeof__(native_gui_caption_pool_bases) native_gui_caption_pool_bases;
_Static_assert(sizeof(native_gui_caption_pool_bases)==24,"native_gui_caption_pool_bases RAM extent");
