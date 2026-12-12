#ifndef NATIVE_GUI_PACKED_ROWS_H
#define NATIVE_GUI_PACKED_ROWS_H
#include "raster_pixel.h"
typedef struct {
    u32 dma_source,dma_destination;
    int first_bits,phase,last_index,complement,shift,destination_offset,index,carry,scratch_length,use_dma;
    u8 partial,pad49[3];u32 destination;
    u8 scratch[64];
    u32 pixels;short x,y,width;u8 pad130[2];u32 source;u8 source_phase,pad137[3];
} RowState;
_Static_assert(__builtin_offsetof(RowState,scratch)==56 && __builtin_offsetof(RowState,pixels)==120 &&
    __builtin_offsetof(RowState,source_phase)==136 && sizeof(RowState)==140,"original row state ABI");
extern volatile RowState native_gui_row_state;
extern const volatile u8 native_gui_row_keep_low[],native_gui_row_keep_high[];
void native_gui_hw_CopyBytes(const volatile u8*,volatile u8*,unsigned,unsigned);
void native_gui_packed2_CopyRow(void);
void native_gui_packed2_BlitRow(volatile u8*,int,int,int,const volatile u8*,unsigned);
void native_gui_packed2_SolidRow(volatile u8*,int,int,int,unsigned);
void native_gui_fb2_DrawHLine(volatile GC*,int,int,int,unsigned);
void native_gui_fb2_DrawVLine(volatile GC*,int,int,int,unsigned);
void native_gui_gc_FillRect(volatile GC*,int,int,int,int,unsigned);
static inline int add32(int a,int b){return (int)((u32)a+(u32)b);}
static inline int sub32(int a,int b){return (int)((u32)a-(u32)b);}
static inline int asr2(int a){return (int)(((u32)a>>2)|(a<0?0xc0000000u:0));}
static inline u8 load_at(u32 base,int offset){return *(const volatile u8*)(base+(u32)offset);}
static inline void store_at(u32 base,int offset,u8 value){*(volatile u8*)(base+(u32)offset)=value;}
#endif
