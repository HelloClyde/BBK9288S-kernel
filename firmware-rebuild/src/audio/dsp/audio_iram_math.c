/* SPDX-License-Identifier: Apache-2.0
 * Word16 and Word32 operations in the speech overlay. Overflow is sticky.
 * The compiler target is C33 with sign-propagating signed right shift. */
#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define OVERFLOW SPEECH_WORD(overflow)

FN(native_audio_iram_Add16)
int native_audio_iram_Add16(int x,int y)
{
    return native_audio_iram_Limit16((short)x+(short)y);
}
FN(native_audio_iram_Sub16)
int native_audio_iram_Sub16(int x,int y)
{
    return native_audio_iram_Limit16((short)x-(short)y);
}
FN(native_audio_iram_Abs16)
int native_audio_iram_Abs16(int value)
{
    int x=(short)value;
    if(x>=0)return x;
    return -x>32767?32767:-x;
}
FN(native_audio_iram_Left16)
int native_audio_iram_Left16(int value,int count)
{
    int x=(short)value,n=(short)count;
    if(n<0)return x>>(n< -15?15:-n);
    if(n>15)n=16;
    return native_audio_iram_Limit16((int)((unsigned)x<<n));
}
FN(native_audio_iram_Right16)
int native_audio_iram_Right16(int value,int count)
{
    int x=(short)value,n=(short)count;
    if(n<0)return native_audio_iram_Left16(x,n< -16?16:-n);
    return x>>(n>15?15:n);
}
FN(native_audio_iram_ProductQ15)
int native_audio_iram_ProductQ15(int x,int y)
{
    return native_audio_iram_Limit16(((short)x*(short)y)>>15);
}

FN(native_audio_iram_Negate16)
int native_audio_iram_Negate16(int x)
{
    int y=-(short)x;
    return y>32767?32767:y;
}
FN(native_audio_iram_Left32)
int native_audio_iram_Left32(int x,int count)
{
    int n=(short)count;
    if(n<=0)return x>>(n< -31?31:-n);
    while(n-->0){
        if(x>0x3fffffff){OVERFLOW=1;return 0x7fffffff;}
        if(x< -0x40000000){OVERFLOW=1;return (-0x7fffffff-1);}
        x+=x;
    }
    return x;
}
FN(native_audio_iram_Right32)
int native_audio_iram_Right32(int x,int count)
{
    int n=(short)count;
    if(n<0)return native_audio_iram_Left32(x,n< -32?32:-n);
    return x>>(n>31?31:n);
}
FN(native_audio_iram_HighWord)
int native_audio_iram_HighWord(int x)
{
    return (int)((unsigned)x<<16);
}
FN(native_audio_iram_LowWord)
int native_audio_iram_LowWord(int x)
{
    return (short)x;
}
FN(native_audio_iram_RoundedRight32)
int native_audio_iram_RoundedRight32(int x,int count)
{
    int n=(short)count;
    if(n>31)return 0;
    int shifted=native_audio_iram_Right32(x,n);
    if(n>0 && ((x>>(n-1))&1))shifted++;
    return shifted;
}
FN(native_audio_iram_RatioQ15)
int native_audio_iram_RatioQ15(int x,int y)
{
    int a=(short)x,b=(short)y;
    if(a<=0 || b<=0 || a>b)return 0;
    if(a==b)return 32767;
    int result=0;
    for(int i=0;i<15;i++){
        result+=result;
        a+=a;
        if(a>=b){a-=b;result++;}
    }
    return result;
}
FN(native_audio_iram_Normalize32)
int native_audio_iram_Normalize32(int x)
{
    unsigned bits=(unsigned)x<<1;
    if(!bits)return 32;
    int count=0;
    while((int)bits>=0){bits<<=1;count++;}
    return count;
}

FN(native_audio_iram_RoundedRight16)
int native_audio_iram_RoundedRight16(int x,int n)
{
    return (short)(native_audio_iram_Right16(x,n)+((x&16)!=0));
}
FN(native_audio_iram_Abs32)
int native_audio_iram_Abs32(int x)
{
    if(x>=0)return x;
    unsigned magnitude=0u-(unsigned)x;
    return magnitude>0x7fffffffu?0x7fffffff:(int)magnitude;
}
FN(native_audio_iram_Normalize16)
int native_audio_iram_Normalize16(int value)
{
    int n=native_audio_iram_Normalize32((int)((unsigned)value<<16));
    return n>16?16:n;
}
