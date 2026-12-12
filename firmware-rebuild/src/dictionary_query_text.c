/* Original text byte/bit engine. Ordinary C only; no format assumptions.
 * Volatile byte/halfword/word accesses preserve producer ordering and aliases.
 * Invalid source ranges and incomplete reads retain the original open domain. */
#include "native_dictionary_query_text.h"
#define DQTEXT_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define TW(a) (*(volatile unsigned *)(a))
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
    if(row>(int)TW(0x22e443cu))return -1;
    TW(0x22e444cu)=(unsigned)output;
    unsigned last=(unsigned)row+(unsigned)count;
    if((int)last>(int)TW(0x22e443cu)){
        unsigned excess=last-(unsigned)TH(0x22e443cu);
        count=half_signed((unsigned)count-excess);
        if(count==0)return -1;
    }
    TW(0x22e4444u)=(unsigned)(row>>4);
    /* C33 sequence rounds the signed quotient toward zero. Negative rows
     * already returned above; retaining %16 also states the actual contract. */
    TH(0x22e4448u)=(unsigned short)(row%16);
    TH(0x22e444au)=(unsigned short)((unsigned)count-1u);
    (void)native_dictionary_ConsumeText();
    if((int)TH(0x2386b62u)>capacity)
        (void)native_dictionary_ErrorMessage((const char *)0x22053d0u);
    return count;
}

DQTEXT_FN(native_dictionary_ConsumeText)
unsigned native_dictionary_ConsumeText(void)
{
    TW(0x2386b5cu)=0;
    TB(0x2386b60u)=0;
    TH(0x2386b62u)=0;
    TH(0x22e31d4u)=0;
    TH(0x22e37d0u)=0;
    TW(0x22e31d0u)=0x56fu;
    (void)native_dictionary_ReadTextOffset();
    unsigned start=TW(0x22e4438u);
    unsigned offset=TW(0x22e4454u);
    unsigned position=start+offset;
    TW(0x22e4458u)=position;
    unsigned available=TW(0x22e4440u)-position;
    unsigned length;
    if(available>0x5000u)length=0x5000u;
    else{
        unsigned end=TW(0x22e4440u);
        position=TW(0x22e4458u);
        length=end-position;
    }
    struct u_FAT_FILE *file=(struct u_FAT_FILE *)TW(0x2386b64u);
    (void)native_fs_abs_read((void *)0x22e445cu,position,length,file);
    (void)native_dictionary_ExpandText();
    return TH(0x2386b62u);
}

DQTEXT_FN(native_dictionary_ReadTextOffset)
unsigned native_dictionary_ReadTextOffset(void)
{
    /* Original reads only three bytes into an uninitialized automatic object.
     * No memset/default is added. Incomplete read equivalence is OPEN. */
    union {unsigned word;unsigned char bytes[4];} volatile raw;
    TW(0x22e4454u)=0;
    unsigned block=TW(0x22e4444u);
    unsigned position=block*3u+TW(0x22e4430u);
    TW(0x22e4450u)=position;
    struct u_FAT_FILE *file=(struct u_FAT_FILE *)TW(0x2386b64u);
    (void)native_fs_abs_read((void *)&raw,position,3,file);
    unsigned char last=raw.bytes[2];
    unsigned char first=raw.bytes[0];
    raw.bytes[2]=first;
    raw.bytes[0]=last;
    raw.bytes[3]=0;
    unsigned value=raw.word;
    TW(0x22e4454u)=value;
    return value;
}

DQTEXT_FN(native_dictionary_ReadTextBit)
unsigned native_dictionary_ReadTextBit(void)
{
    int previous=(int)TW(0x2386b5cu);
    unsigned remaining=(unsigned)previous-1u;
    TW(0x2386b5cu)=remaining;
    /* JRGE consumes SUB's signed overflow flag as well as sign. In particular
     * old INT_MIN must refill even though the wrapped result is INT_MAX. */
    if(previous<1){
        TW(0x2386b5cu)=7;
        unsigned index=TH(0x22e37d0u);
        TH(0x22e37d0u)=(unsigned short)(index+1u);
        unsigned value=TB(0x22e445cu+(unsigned)half_signed(index));
        TB(0x2386b60u)=(unsigned char)value;
        return value>>7;
    }
    unsigned value=TB(0x2386b60u);
    unsigned shift=TB(0x2386b5cu)&31u;
    return (value>>shift)&1u;
}

DQTEXT_FN(native_dictionary_ReadTextBits)
unsigned native_dictionary_ReadTextBits(unsigned raw_count)
{
    unsigned count=(unsigned char)raw_count;
    unsigned remaining=TW(0x2386b5cu),accumulator=0;
    if((int)count>(int)remaining){
        unsigned byte=TB(0x2386b60u);
        unsigned index=TH(0x22e37d0u);
        unsigned consumed=TW(0x2386b58u);
        do{
            unsigned available=TB(0x2386b5cu);
            count=(unsigned char)(count-available);
            unsigned mask=(1u<<(available&31u))-1u;
            accumulator=(unsigned short)(accumulator|
                (((unsigned char)byte&mask)<<(count&31u)));
            unsigned old_index=(unsigned short)index;
            index=old_index+1u;
            byte=TB(0x22e445cu+(unsigned)half_signed(old_index));
            TW(0x2386b5cu)=8;
            ++consumed; /* CALL-independent original delayed branch slot. */
        }while((int)count>8);
        TW(0x2386b58u)=consumed;
        TH(0x22e37d0u)=(unsigned short)index;
        TB(0x2386b60u)=(unsigned char)byte;
        remaining=TW(0x2386b5cu);
    }
    TW(0x2386b5cu)=remaining-count;
    unsigned byte=TB(0x2386b60u);
    unsigned shift=TB(0x2386b5cu)&31u;
    unsigned mask=(1u<<(count&31u))-1u;
    return (unsigned short)(accumulator|((byte>>shift)&mask));
}

DQTEXT_FN(native_dictionary_EmitTextByte)
int native_dictionary_EmitTextByte(void)
{
    unsigned symbol=TH(0x22e37c8u);
    if(symbol!=0){
        unsigned row=TH(0x22e31d4u);
        unsigned start=TH(0x22e4448u);
        if(row<start)return 0;
        unsigned written=TH(0x2386b62u);
        unsigned destination=TW(0x22e444cu)+written;
        unsigned char byte=TB(0x22e37c8u);
        TB(destination)=byte;
    }else{
        unsigned row=TH(0x22e31d4u)+1u;
        TH(0x22e31d4u)=(unsigned short)row;
        row=(unsigned short)row;
        unsigned start=TH(0x22e4448u);
        unsigned last=TH(0x22e444au);
        if((int)row>(int)(start+last)){
            unsigned written=TH(0x2386b62u);
            unsigned destination=TW(0x22e444cu)+written;
            TB(destination)=0;
            written=TH(0x2386b62u);
            TH(0x2386b62u)=(unsigned short)(written+1u);
            return -1;
        }
        row=TH(0x22e31d4u);
        start=TH(0x22e4448u);
        if(row<=start)return 0;
        unsigned written=TH(0x2386b62u);
        unsigned destination=TW(0x22e444cu)+written;
        TB(destination)=0;
    }
    unsigned written=TH(0x2386b62u);
    TH(0x2386b62u)=(unsigned short)(written+1u);
    return 0;
}

DQTEXT_FN(native_dictionary_ExpandText)
int native_dictionary_ExpandText(void)
{
    int ring_count=0;
    for(;;){
        TH(0x22e4390u)=512;
        do{
            unsigned bit=(unsigned char)native_dictionary_ReadTextBit();
            unsigned node=TH(0x22e4390u);
            unsigned table=bit?TW(0x22e442cu):TW(0x22e4428u);
            unsigned next=TH(table+node*2u-1024u);
            TH(0x22e4390u)=(unsigned short)next;
        }while((unsigned)TH(0x22e4390u)>511u);
        unsigned symbol=TH(0x22e4390u);
        TH(0x22e37c8u)=(unsigned short)symbol;
        if(symbol==256u){
            TH(0x22e37c8u)=0;
            if((signed char)native_dictionary_EmitTextByte()<0)return 0;
            TB(0x2386b60u)=0;
            TW(0x2386b5cu)=0;
            ring_count=0;
        }else if((unsigned)TH(0x22e37c8u)<=255u){
            if((signed char)native_dictionary_EmitTextByte()<0)return 0;
            unsigned char byte=TB(0x22e37c8u);
            TB(0x22e31ecu+(unsigned)ring_count)=byte;
            ring_count=half_signed((unsigned)ring_count+1u);
            if(ring_count==0x56f)ring_count=0;
        }else{
            unsigned code=TH(0x22e37c8u);
            unsigned group=(code-0x101u)>>5;
            code=TH(0x22e37c8u);
            int length=half_signed(code-0xfeu-group*32u);
            unsigned bits=TB(0x2205394u+group);
            unsigned extra=native_dictionary_ReadTextBits(bits);
            unsigned base=TH(0x2205398u+group*2u);
            int distance=half_signed(extra+(unsigned)length+base);
            int source=half_signed((unsigned)ring_count-(unsigned)distance);
            if(source<0)source=half_signed((unsigned)source+0x56fu);
            int target=ring_count;
            for(int copied=0;copied<length;copied=half_signed((unsigned)copied+1u)){
                unsigned char byte=TB(0x22e31ecu+(unsigned)source);
                TH(0x22e37c8u)=byte;
                if((signed char)native_dictionary_EmitTextByte()<0)return 0;
                /* Reload after Emit: destination may alias source/ring/state. */
                byte=TB(0x22e31ecu+(unsigned)source);
                TB(0x22e31ecu+(unsigned)target)=byte;
                target=half_signed((unsigned)target+1u);
                source=half_signed((unsigned)source+1u);
                if(target==0x56f)target=0;
                if(source==0x56f)source=0;
            }
            ring_count=half_signed((unsigned)ring_count+(unsigned)length);
            if(ring_count>0x56e)ring_count=half_signed((unsigned)ring_count-0x56fu);
        }
    }
}
