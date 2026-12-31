/* SPDX-License-Identifier: Apache-2.0 - original shared GIF LZW state machine. */
#include "native_gui_gif.h"
#include "native_runtime.h"
#define G native_gui_gif_decoder
static inline int add(int a,int b){return(int)((u32)a+(u32)b);}
static inline int table_read(const volatile int *base,int index)
{return *(const volatile int*)((u32)base+(u32)index*4u);}
static inline void table_write(volatile int *base,int index,int value)
{*(volatile int*)((u32)base+(u32)index*4u)=value;}
static inline void push(int value)
{int *p=G.stack_pointer;*(volatile int*)p=value;G.stack_pointer=(int*)((u32)p+4u);}
static inline int pop(void)
{int *p=(int*)((u32)G.stack_pointer-4u);G.stack_pointer=p;return *(volatile int*)p;}
FN(native_gui_gif_GetCode)
int native_gui_gif_GetCode(const u8 **cursor,int bits,int initialize)
{
    if(initialize){G.current_bit=0;G.last_bit=0;G.done=0;return 0;}
    if(add(G.current_bit,bits)>=G.last_bit){
        if(G.done && G.current_bit>=G.last_bit)return -1;
        /* The first refill can read the two bytes just before bits[]. They
         * are part of the adjacent extension buffer in this same RAM object. */
        volatile u8 *storage=(volatile u8*)&G;
        unsigned base=__builtin_offsetof(NativeGifDecoder,bits);
        G.bits[0]=storage[base+(u32)G.last_byte-2u];
        G.bits[1]=storage[base+(u32)G.last_byte-1u];
        int count=(u8)native_gui_gif_ReadBlock(cursor,(u8*)G.bits+2);
        if(!count)G.done=1;
        G.last_byte=count+2;G.current_bit=add(add(G.current_bit,-G.last_bit),16);G.last_bit=G.last_byte*8;
    }
    unsigned value=0;int position=G.current_bit;
    for(int i=0;i<bits;++i,++position){
        int byte_index=position/8;
        int multiple=(position<0?add(position,7):position)&~7;
        unsigned shift=(unsigned)(position-multiple)&31u;
        unsigned at=__builtin_offsetof(NativeGifDecoder,bits)+(u32)byte_index;
        unsigned bit=(((volatile u8*)&G)[at]>>shift)&1u;
        value|=bit<<((unsigned)i&31u);
    }
    G.current_bit=add(G.current_bit,bits);return(int)value;
}
static void reset_table(int first_initialization)
{
    int i=0;
    for(;i<G.clear_code;++i){table_write(G.prefix,i,0);table_write(G.suffix,i,i);}
    for(;i<4096;++i){
        table_write(G.prefix,i,0);
        /* Verified original initialization writes suffix[0], whereas the
         * clear-code path writes suffix[i]. Keep this native state quirk. */
        table_write(G.suffix,first_initialization?0:i,0);
    }
}
FN(native_gui_gif_LZWByte)
int native_gui_gif_LZWByte(const u8 **cursor,int initialize,int initial_size)
{
    if(initialize){
        G.set_code_size=initial_size;G.code_size=add(initial_size,1);
        G.clear_code=(int)(1u<<((u8)initial_size&31u));G.end_code=add(G.clear_code,1);
        G.max_code_size=(int)((u32)G.clear_code*2u);G.max_code=add(G.clear_code,2);
        native_gui_gif_GetCode(cursor,0,1);native_gui_gif_fresh=1;
        reset_table(1);G.stack_pointer=(int*)G.stack;return 0;
    }
    if(native_gui_gif_fresh){
        native_gui_gif_fresh=0;int code;
        do{code=native_gui_gif_GetCode(cursor,G.code_size,0);G.first_code=code;G.old_code=code;}while(code==G.clear_code);
        return code;
    }
    if((u32)G.stack_pointer>(u32)G.stack)return pop();
    for(;;){
        int code=native_gui_gif_GetCode(cursor,G.code_size,0);
        if(code<0)return code;
        if(code==G.clear_code){
            reset_table(0);G.code_size=add(G.set_code_size,1);G.max_code_size=(int)((u32)G.clear_code*2u);
            G.max_code=add(G.clear_code,2);G.stack_pointer=(int*)G.stack;
            code=native_gui_gif_GetCode(cursor,G.code_size,0);G.old_code=code;G.first_code=code;return code;
        }
        if(code==G.end_code){
            if(!native_gui_gif_zero_block){u8 buffer[260];while(native_gui_gif_ReadBlock(cursor,buffer)>0){}}
            return -2;
        }
        int incoming=code;
        if(code>=G.max_code){push(G.first_code);code=G.old_code;}
        while(code>=G.clear_code){push(table_read(G.suffix,code));code=table_read(G.prefix,code);}
        G.first_code=table_read(G.suffix,code);push(G.first_code);
        int index=G.max_code;
        if(index<=4095){
            table_write(G.prefix,index,G.old_code);table_write(G.suffix,index,G.first_code);G.max_code=add(index,1);
            if(G.max_code>=G.max_code_size && G.max_code_size<=4095){G.max_code_size=(int)((u32)G.max_code_size*2u);G.code_size=add(G.code_size,1);}
        }
        G.old_code=incoming;
        if((u32)G.stack_pointer>(u32)G.stack)return pop();
    }
}

__attribute__((used,aligned(4),section(".bss.native_gui_gif_fresh")))
__typeof__(native_gui_gif_fresh) native_gui_gif_fresh;
_Static_assert(sizeof(native_gui_gif_fresh)==4,"native_gui_gif_fresh RAM extent");
