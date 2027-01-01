/* SPDX-License-Identifier: Apache-2.0 - ordinary PEN feature math and ranking.
 * Every model table argument is a typed data pointer; no model bytes execute. */
#include "native_runtime_integer.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
static short ratio128(short numerator,short denominator)
{
    short scaled=(short)((unsigned)(int)numerator<<7);
    return(short)native_runtime_map_divide((unsigned)(int)scaled,(unsigned)(int)denominator);
}
FN(native_pen_AngleFromRatio)
short native_pen_AngleFromRatio(short first,short second,const unsigned short *thresholds)
{
    if(first==second)return 45;
    short ratio=first>second?ratio128(first,second):ratio128(second,first);
    int low=0,high=44,middle=22;
    for(;;){
        if((int)ratio>(int)thresholds[middle])low=middle;
        else high=middle;
        middle=(short)((low+high)>>1);
        if(low==middle)break;
    }
    return(short)(first>second?45-middle:middle+45);
}

FN(native_pen_ProjectVector)
void native_pen_ProjectVector(const unsigned short *input,short input_count,
                             short *output,short output_count,
                             const unsigned short *matrix,short shift)
{
    const unsigned short *end=input+input_count;
    for(short row=0;row<output_count;++row){
        const unsigned short *p=input;unsigned accumulator=0;
        do{
            /* The factory format always supplies a multiple of eight. The
             * eight products are unconditional even for invalid dimensions. */
            for(unsigned lane=0;lane<8;++lane){
                accumulator+=(unsigned)((int)(short)*matrix++*(int)(short)*p++);
            }
        }while(p<end);
        int scaled=(int)accumulator>>8;
        scaled>>=((unsigned short)shift&31u);
        short value=(short)scaled;
        if(value>127)value=127;if(value< -127)value=-127;
        *output++=(short)(value+128);
    }
}

FN(native_pen_AccumulateSort)
int native_pen_AccumulateSort(unsigned short *scores,unsigned short *labels,
                             short count,const unsigned short *lookup_indices,
                             const unsigned short *weights)
{
    for(short i=0;i<count;++i)scores[i]=(unsigned short)(scores[i]+weights[lookup_indices[i]]);
    for(short i=0;i<count;++i){
        for(short j=(short)(count-1);j>i;--j){
            if(scores[j]<scores[j-1]){
                unsigned short value=scores[j];scores[j]=scores[j-1];scores[j-1]=value;
                value=labels[j];labels[j]=labels[j-1];labels[j-1]=value;
            }
        }
    }
    return 0;
}
