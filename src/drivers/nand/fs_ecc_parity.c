/* SPDX-License-Identifier: Apache-2.0
 * Four complete original179-instruction algorithms; no hardware or old body. */
#include "native_fs_physical_state.h"
#include "native_fs_ecc_parity.h"
#define ECC_FN(n) __attribute__((used,noinline,section(".c_" #n)))

ECC_FN(native_fs_TransformEcc)
unsigned native_fs_TransformEcc(unsigned raw)
{
    unsigned char part[3];
    part[0]=(unsigned char)(((~(raw>>16))&255u)>>2);
    part[1]=(unsigned char)~(raw>>8);
    part[2]=(unsigned char)~raw;
    unsigned middle=0,low=0,high=0;
    for(int pass=0;pass<=1;++pass){
        if(pass)part[1]=part[2];
        int source=(signed char)part[1];
        for(int bit=7;bit>=0;bit-=2){
            middle=(middle<<1)|((unsigned)(source>>bit)&1u);
            low=(low<<1)|((unsigned)(source>>(bit-1))&1u);
        }
        source=(signed char)part[0];
        for(int bit=pass?6:7;bit>=0;bit-=2)
            high=(high<<1)|((unsigned)(source>>bit)&1u);
    }
    return((high&255u)<<16)|((middle&255u)<<8)|(low&255u);
}

ECC_FN(native_fs_CorrectEcc256)
int native_fs_CorrectEcc256(unsigned char *data,unsigned first,unsigned second)
{
    unsigned first_code=native_fs_TransformEcc(first);
    unsigned difference=native_fs_TransformEcc(second)^first_code;
    unsigned low=difference&255u;
    unsigned byte_index=(difference>>8)&255u;
    unsigned lower_bit_group=(difference>>16)&7u;
    unsigned bit_index=(difference>>20)&7u;
    if(low!=((~byte_index)&255u))return -1;
    if(lower_bit_group!=((~bit_index)&7u))return -1;
    /* Codes were scalar inputs; only this one payload byte is read/written.
     * Unsigned address addition retains the original32-bit address operation. */
    volatile unsigned char *target=(volatile unsigned char*)((unsigned)data+byte_index);
    unsigned char value=*target;
    *target=(unsigned char)(value^(1u<<bit_index));
    return 0;
}

ECC_FN(native_fs_CheckBlockParity)
int native_fs_CheckBlockParity(unsigned raw)
{
    unsigned value=(unsigned short)raw;
    unsigned count=0;
    for(unsigned mask=0x8000u;mask;mask>>=1)
        if(value&mask)++count;
    return(count&1u)?-1:0;
}

ECC_FN(native_fs_EncodeBlockParity)
unsigned native_fs_EncodeBlockParity(unsigned raw)
{
    unsigned value=(unsigned short)raw;
    unsigned bound=native_fs_ActiveGeometry.block_limit;
    if(value>=bound)return 0xffffu;
    value=(unsigned short)(value<<1);
    unsigned count=0;
    for(unsigned mask=0x8000u;mask!=1u;mask>>=1)
        if(value&mask)++count;
    if(count&1u)value|=1u;
    return value;
}
