/* SPDX-License-Identifier: Apache-2.0 */
#include "native_runtime_integer.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))

/* This is a low-byte sentinel scan. It returns the terminating byte, not
 * the number of characters or the postincremented source address. */
FN(native_fs_ScanWideLowBytes)
unsigned native_fs_ScanWideLowBytes(const volatile unsigned char *source)
{
    unsigned value;
    do{
        value=*source;
        source=(const volatile unsigned char*)((unsigned)source+2u);
    }while(value);
    return value;
}

FN(native_fs_DecodeClockSeconds)
unsigned native_fs_DecodeClockSeconds(unsigned date,unsigned time,volatile unsigned *result)
{
    date=(unsigned short)date;
    time=(unsigned short)time;
    unsigned seconds=(time&31u)*2u;
    seconds+=((time>>5)&63u)*60u+(time>>11)*3600u;
    unsigned day=date&31u,month=(date>>5)&15u;
    /* Preserve the stock epoch offset (90) and its century correction. */
    unsigned year=(date>>9)+90u;
    *result=seconds;
    unsigned days=(year-70u)/4u;
    if(year>99u)--days;
    days+=(year-70u)*365u;
    days+=native_runtime_map_divide(3057u*month-3007u,100u);
    if(month>2u){
        unsigned full_year=year+1900u;
        if(!native_runtime_signed_remainder(full_year,400u) ||
           (!(full_year&3u)&&native_runtime_signed_remainder(full_year,100u)))--days;
        else days-=2u;
    }
    days+=day;
    unsigned total=days*86400u+*result;
    *result=total;
    return total;
}

static __attribute__((always_inline)) inline unsigned count_zeros(unsigned value)
{
    unsigned count=0;
    for(unsigned mask=1;mask;mask=(unsigned char)(mask<<1))
        if(!(value&mask))++count;
    return count;
}
FN(native_fs_Nand0CountZeroBits)
unsigned native_fs_Nand0CountZeroBits(unsigned value)
{
    return count_zeros((unsigned char)value);
}
FN(native_fs_Nand1CountZeroBits)
unsigned native_fs_Nand1CountZeroBits(unsigned value)
{
    return count_zeros((unsigned char)value);
}
