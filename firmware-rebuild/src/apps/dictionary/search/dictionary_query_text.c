/* Original text byte/bit engine. Ordinary C only; no format assumptions.
 * Volatile byte/halfword/word accesses preserve producer ordering and aliases.
 * Invalid source ranges and incomplete reads retain the original open domain. */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_decoder_ram.h"
#include "native_dictionary_source_ram.h"
#include "native_dictionary_reader_state.h"
#include "native_dictionary_query_text.h"
#define DQTEXT_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define TH(a) (*(volatile unsigned short *)(a))
#define TB(a) (*(volatile unsigned char *)(a))
static __attribute__((always_inline)) inline int half_signed(unsigned value)
{return (int)(short)value;}

DQTEXT_FN(native_dictionary_ReadText)
int native_dictionary_ReadText(int row,unsigned char *output,int raw_capacity,int raw_count)
{
    int capacity=half_signed((unsigned)raw_capacity);
    int count=half_signed((unsigned)raw_count);
    if(row<0)return 0;
    if(row>(int)DICT_READER.entry_count.word)return -1;
    DICT_READER.output_address=(unsigned)output;
    unsigned last=(unsigned)row+(unsigned)count;
    if((int)last>(int)DICT_READER.entry_count.word){
        unsigned excess=last-(unsigned)DICT_READER.entry_count.low;
        count=half_signed((unsigned)count-excess);
        if(count==0)return -1;
    }
    DICT_READER.block_number=(unsigned)(row>>4);
    /* C33 sequence rounds the signed quotient toward zero. Negative rows
     * already returned above; retaining %16 also states the actual contract. */
    DICT_READER.first_in_block=(unsigned short)(row%16);
    DICT_READER.last_delta=(unsigned short)((unsigned)count-1u);
    (void)native_dictionary_ConsumeText();
    if((int)DICT_SOURCE_RAM.written>capacity)
        (void)native_dictionary_ErrorMessage((const char *)BBK_DICT_CONFIG_ROM(space_error));
    return count;
}

DQTEXT_FN(native_dictionary_ConsumeText)
unsigned native_dictionary_ConsumeText(void)
{
    DICT_SOURCE_RAM.bits_left.word=0;
    DICT_SOURCE_RAM.current_byte=0;
    DICT_SOURCE_RAM.written=0;
    DICT_RANGE.row=0;
    DICT_INPUT.next_byte=0;
    DICT_RANGE.history_size=(unsigned)BBK_DICT_HISTORY_SIZE;
    (void)native_dictionary_ReadTextOffset();
    unsigned start=DICT_READER.text_start;
    unsigned offset=DICT_READER.block_offset;
    unsigned position=start+offset;
    DICT_READER.read_position=position;
    unsigned available=DICT_READER.file_end-position;
    unsigned length;
    if(available>(unsigned)BBK_DICT_INPUT_SIZE)length=(unsigned)BBK_DICT_INPUT_SIZE;
    else{
        unsigned end=DICT_READER.file_end;
        position=DICT_READER.read_position;
        length=end-position;
    }
    struct u_FAT_FILE *file=(struct u_FAT_FILE *)DICT_SOURCE_RAM.file;
    (void)native_fs_abs_read((void *)DICT_TEXT_BASE,position,length,file);
    (void)native_dictionary_ExpandText();
    return DICT_SOURCE_RAM.written;
}

DQTEXT_FN(native_dictionary_ReadTextOffset)
unsigned native_dictionary_ReadTextOffset(void)
{
    /* Original reads only three bytes into an uninitialized automatic object.
     * No memset/default is added. Incomplete read equivalence is OPEN. */
    union {unsigned word;unsigned char bytes[4];} volatile raw;
    DICT_READER.block_offset=0;
    unsigned block=DICT_READER.block_number;
    unsigned position=block*3u+DICT_READER.index_start;
    DICT_READER.index_position=position;
    struct u_FAT_FILE *file=(struct u_FAT_FILE *)DICT_SOURCE_RAM.file;
    (void)native_fs_abs_read((void *)&raw,position,3,file);
    unsigned char last=raw.bytes[2];
    unsigned char first=raw.bytes[0];
    raw.bytes[2]=first;
    raw.bytes[0]=last;
    raw.bytes[3]=0;
    unsigned value=raw.word;
    DICT_READER.block_offset=value;
    return value;
}

DQTEXT_FN(native_dictionary_ReadTextBit)
unsigned native_dictionary_ReadTextBit(void)
{
    int previous=(int)DICT_SOURCE_RAM.bits_left.word;
    unsigned remaining=(unsigned)previous-1u;
    DICT_SOURCE_RAM.bits_left.word=remaining;
    /* JRGE consumes SUB's signed overflow flag as well as sign. In particular
     * old INT_MIN must refill even though the wrapped result is INT_MAX. */
    if(previous<1){
        DICT_SOURCE_RAM.bits_left.word=7;
        unsigned index=DICT_INPUT.next_byte;
        DICT_INPUT.next_byte=(unsigned short)(index+1u);
        unsigned value=TB(DICT_TEXT_BASE+(unsigned)half_signed(index));
        DICT_SOURCE_RAM.current_byte=(unsigned char)value;
        return value>>7;
    }
    unsigned value=DICT_SOURCE_RAM.current_byte;
    unsigned shift=DICT_SOURCE_RAM.bits_left.low&31u;
    return (value>>shift)&1u;
}

DQTEXT_FN(native_dictionary_ReadTextBits)
unsigned native_dictionary_ReadTextBits(unsigned raw_count)
{
    unsigned count=(unsigned char)raw_count;
    unsigned remaining=DICT_SOURCE_RAM.bits_left.word,accumulator=0;
    if((int)count>(int)remaining){
        unsigned byte=DICT_SOURCE_RAM.current_byte;
        unsigned index=DICT_INPUT.next_byte;
        unsigned consumed=DICT_SOURCE_RAM.consumed;
        do{
            unsigned available=DICT_SOURCE_RAM.bits_left.low;
            count=(unsigned char)(count-available);
            unsigned mask=(1u<<(available&31u))-1u;
            accumulator=(unsigned short)(accumulator|
                (((unsigned char)byte&mask)<<(count&31u)));
            unsigned old_index=(unsigned short)index;
            index=old_index+1u;
            byte=TB(DICT_TEXT_BASE+(unsigned)half_signed(old_index));
            DICT_SOURCE_RAM.bits_left.word=8;
            ++consumed; /* CALL-independent original delayed branch slot. */
        }while((int)count>8);
        DICT_SOURCE_RAM.consumed=consumed;
        DICT_INPUT.next_byte=(unsigned short)index;
        DICT_SOURCE_RAM.current_byte=(unsigned char)byte;
        remaining=DICT_SOURCE_RAM.bits_left.word;
    }
    DICT_SOURCE_RAM.bits_left.word=remaining-count;
    unsigned byte=DICT_SOURCE_RAM.current_byte;
    unsigned shift=DICT_SOURCE_RAM.bits_left.low&31u;
    unsigned mask=(1u<<(count&31u))-1u;
    return (unsigned short)(accumulator|((byte>>shift)&mask));
}

DQTEXT_FN(native_dictionary_EmitTextByte)
int native_dictionary_EmitTextByte(void)
{
    unsigned symbol=DICT_SYMBOL.code;
    if(symbol!=0){
        unsigned row=DICT_RANGE.row;
        unsigned start=DICT_READER.first_in_block;
        if(row<start)return 0;
        unsigned written=DICT_SOURCE_RAM.written;
        unsigned destination=DICT_READER.output_address+written;
        unsigned char byte=DICT_SYMBOL.low;
        TB(destination)=byte;
    }else{
        unsigned row=DICT_RANGE.row+1u;
        DICT_RANGE.row=(unsigned short)row;
        row=(unsigned short)row;
        unsigned start=DICT_READER.first_in_block;
        unsigned last=DICT_READER.last_delta;
        if((int)row>(int)(start+last)){
            unsigned written=DICT_SOURCE_RAM.written;
            unsigned destination=DICT_READER.output_address+written;
            TB(destination)=0;
            written=DICT_SOURCE_RAM.written;
            DICT_SOURCE_RAM.written=(unsigned short)(written+1u);
            return -1;
        }
        row=DICT_RANGE.row;
        start=DICT_READER.first_in_block;
        if(row<=start)return 0;
        unsigned written=DICT_SOURCE_RAM.written;
        unsigned destination=DICT_READER.output_address+written;
        TB(destination)=0;
    }
    unsigned written=DICT_SOURCE_RAM.written;
    DICT_SOURCE_RAM.written=(unsigned short)(written+1u);
    return 0;
}

DQTEXT_FN(native_dictionary_ExpandText)
int native_dictionary_ExpandText(void)
{
    int ring_count=0;
    for(;;){
        DICT_LOOKUP.node=512;
        do{
            unsigned bit=(unsigned char)native_dictionary_ReadTextBit();
            unsigned node=DICT_LOOKUP.node;
            unsigned table=bit?DICT_BRANCHES.one:DICT_BRANCHES.zero;
            unsigned next=TH(table+node*2u-1024u);
            DICT_LOOKUP.node=(unsigned short)next;
        }while((unsigned)DICT_LOOKUP.node>511u);
        unsigned symbol=DICT_LOOKUP.node;
        DICT_SYMBOL.code=(unsigned short)symbol;
        if(symbol==256u){
            DICT_SYMBOL.code=0;
            if((signed char)native_dictionary_EmitTextByte()<0)return 0;
            DICT_SOURCE_RAM.current_byte=0;
            DICT_SOURCE_RAM.bits_left.word=0;
            ring_count=0;
        }else if((unsigned)DICT_SYMBOL.code<=255u){
            if((signed char)native_dictionary_EmitTextByte()<0)return 0;
            unsigned char byte=DICT_SYMBOL.low;
            TB(DICT_HISTORY_BASE+(unsigned)ring_count)=byte;
            ring_count=half_signed((unsigned)ring_count+1u);
            if(ring_count==BBK_DICT_HISTORY_SIZE)ring_count=0;
        }else{
            unsigned code=DICT_SYMBOL.code;
            unsigned group=(code-0x101u)>>5;
            code=DICT_SYMBOL.code;
            int length=half_signed(code-0xfeu-group*32u);
            unsigned bits=TB(BBK_DICT_CONFIG_ROM(code_bits)+group);
            unsigned extra=native_dictionary_ReadTextBits(bits);
            unsigned base=TH(BBK_DICT_CONFIG_ROM(code_base)+group*2u);
            int distance=half_signed(extra+(unsigned)length+base);
            int source=half_signed((unsigned)ring_count-(unsigned)distance);
            if(source<0)source=half_signed((unsigned)source+(unsigned)BBK_DICT_HISTORY_SIZE);
            int target=ring_count;
            for(int copied=0;copied<length;copied=half_signed((unsigned)copied+1u)){
                unsigned char byte=TB(DICT_HISTORY_BASE+(unsigned)source);
                DICT_SYMBOL.code=byte;
                if((signed char)native_dictionary_EmitTextByte()<0)return 0;
                /* Reload after Emit: destination may alias source/ring/state. */
                byte=TB(DICT_HISTORY_BASE+(unsigned)source);
                TB(DICT_HISTORY_BASE+(unsigned)target)=byte;
                target=half_signed((unsigned)target+1u);
                source=half_signed((unsigned)source+1u);
                if(target==BBK_DICT_HISTORY_SIZE)target=0;
                if(source==BBK_DICT_HISTORY_SIZE)source=0;
            }
            ring_count=half_signed((unsigned)ring_count+(unsigned)length);
            if(ring_count>(BBK_DICT_HISTORY_SIZE-1))ring_count=half_signed((unsigned)ring_count-(unsigned)BBK_DICT_HISTORY_SIZE);
        }
    }
}
