#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#include "native_audio_rom.h"
/* SPDX-License-Identifier: Apache-2.0
 * Speech overlay. All accumulator conversions explicitly retain the low
 * 32 bits except where the original called saturating arithmetic. */
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static __attribute__((always_inline)) inline


INLINE int product(int x,int y)
{
    return (int)((unsigned)((short)x*(short)y)<<1);
}

FN(native_audio_iram_DecodePulses)
void native_audio_iram_DecodePulses(int subframe,int signs,int index,short *out)
{
    const short *positions=SPEECH_TABLE(pulse_positions);
    int track=((index&64)>>3)+2*(short)subframe;
    int first=5*(index&7)+positions[track];
    int second=5*((index>>3)&7)+positions[track+1];
    native_audio_iram_Fill16(0,out,40);
    out[first]=(signs&1)?8191:-8192;
    out[second]=(signs&2)?8191:-8192;
}

FN(native_audio_iram_MultiplySplit)
int native_audio_iram_MultiplySplit(int high,int low,int factor)
{
    int fraction=native_audio_iram_ProductQ15(low,factor);
    return native_audio_iram_Add32(product(high,factor),2*fraction);
}

FN(native_audio_iram_PredictGain)
void native_audio_iram_PredictGain(const short *code,short *exponent,short *fraction)
{
    const short *weights=SPEECH_TABLE(predictor_weights);
    const short *history=SPEECH_VECTOR(predictor);
    unsigned energy=0,acc=0;
    for(int i=0;i<40;i++)energy+=(unsigned)(code[i]*code[i]);
    short whole,part;
    native_audio_iram_Log2((int)(energy<<1),&whole,&part);
    int value=native_audio_iram_MultiplySplit(whole,part,-24660);
    value=native_audio_iram_Add32(value,2134784);
    int predictor=native_audio_iram_Left32(value,10);
    for(int i=0;i<4;i++)acc+=(unsigned)(weights[i]*history[i]);
    int predicted=(int)((unsigned)predictor+(acc<<1));
    native_audio_iram_Split32(product(predicted>>16,5443)>>8,exponent,fraction);
}

FN(native_audio_iram_DecodeGain)
void native_audio_iram_DecodeGain(int index,const short *code,int even,short *pitch,short *gain)
{
    const short *table=(const short *)((int)BBK_ROM_SPEECH_BOOKS_GAIN);
    int offset=4*(short)index+2*(1-(short)even);
    *pitch=table[offset];
    int factor=table[offset+1];
    short whole,part;
    native_audio_iram_Log2(factor,&whole,&part);
    whole=native_audio_iram_Sub16(whole,12);
    int rounded=native_audio_iram_RoundedRight16(part,5);
    int scaled=native_audio_iram_Left16(whole,10);
    (void)native_audio_iram_Add16(rounded,scaled);
    int logarithm=native_audio_iram_MultiplySplit(whole,part,24660);
    int prediction=native_audio_iram_RoundWord(native_audio_iram_Left32(logarithm,13));
    native_audio_iram_PredictGain(code,&whole,&part);
    int expanded=native_audio_iram_Exp2(14,part);
    int value=product(factor,expanded);
    *gain=native_audio_iram_Right32(value,native_audio_iram_Sub16(10,whole))>>16;
    native_audio_iram_PushPredictor(prediction);
}

FN(native_audio_iram_AverageLsp)
void native_audio_iram_AverageLsp(const short *samples)
{
    short *history=SPEECH_VECTOR(mean_lsf);
    for(int i=0;i<10;i++){
        int prior=history[i];
        int value=native_audio_iram_Sub32(prior*65536,prior*10486);
        value=native_audio_iram_Add32(value,samples[i]*10486);
        history[i]=native_audio_iram_RoundWord(value);
    }
}

FN(native_audio_iram_LspPolynomial)
void native_audio_iram_LspPolynomial(const short *lsp,int *f)
{
    f[0]=16777216;
    f[1]=-1024*lsp[0];
    for(int order=2;order<=5;order++){
        int x=lsp[2*order-2];
        f[order]=f[order-2];
        for(int i=order;i>=2;i--){
            short high,low;
            native_audio_iram_Split32(f[i-1],&high,&low);
            int term=native_audio_iram_MultiplySplit(high,low,x);
            int correction=native_audio_iram_Left32(term,1);
            f[i]=native_audio_iram_Sub32(native_audio_iram_Add32(f[i],f[i-2]),correction);
        }
        f[1]=native_audio_iram_Sub32(f[1],x*1024);
    }
}

FN(native_audio_iram_LspToLpc)
void native_audio_iram_LspToLpc(const short *lsp,short *out)
{
    int even[6],odd[6];
    native_audio_iram_LspPolynomial(lsp,even);
    native_audio_iram_LspPolynomial(lsp+1,odd);
    for(int i=5;i>0;i--){
        even[i]=native_audio_iram_Add32(even[i],even[i-1]);
        odd[i]=native_audio_iram_Sub32(odd[i],odd[i-1]);
    }
    out[0]=4096;
    for(int i=1;i<=5;i++){
        out[i]=native_audio_iram_RoundedRight32(native_audio_iram_Add32(even[i],odd[i]),13);
        out[11-i]=native_audio_iram_RoundedRight32(native_audio_iram_Sub32(even[i],odd[i]),13);
    }
}

FN(native_audio_iram_InterpolateSpectral)
void native_audio_iram_InterpolateSpectral(const short *past,const short *present,int offset,short *out)
{
    int pos=(short)offset;
    if(!pos){
        for(int i=0;i<10;i++)out[i]=native_audio_iram_Add16(past[i]-(past[i]>>2),present[i]>>2);
    }else if(!native_audio_iram_Sub16(pos,40)){
        for(int i=0;i<10;i++)out[i]=native_audio_iram_Add16(past[i]>>1,present[i]>>1);
    }else if(!native_audio_iram_Sub16(pos,80)){
        for(int i=0;i<10;i++)out[i]=native_audio_iram_Add16(past[i]>>2,present[i]-(present[i]>>2));
    }else if(!native_audio_iram_Sub16(pos,120))native_audio_iram_Copy16(present,out,10);
}

FN(native_audio_iram_InterpolateLpc)
void native_audio_iram_InterpolateLpc(const short *past,const short *present,short *out)
{
    short temp[10];
    for(int frame=0;frame<3;frame++){
        native_audio_iram_InterpolateSpectral(past,present,frame*40,temp);
        native_audio_iram_LspToLpc(temp,out+frame*11);
    }
    native_audio_iram_LspToLpc(present,out+33);
}

FN(native_audio_iram_SpectralArc)
void native_audio_iram_SpectralArc(const short *lsp,short *lsf,int n)
{
    const short *table=(const short *)((int)BBK_ROM_SPEECH_BOOKS_COSINE);
    const short *slope=(const short *)((int)BBK_ROM_SPEECH_BOOKS_SLOPE);
    int index=63;
    for(int i=(short)(n-1);i>=0;i--){
        while(native_audio_iram_Sub16(table[index],lsp[i])<0)index--;
        int residual=native_audio_iram_Sub16(lsp[i],table[index]);
        int value=native_audio_iram_Left32(product(residual,slope[index]),3);
        int fraction=native_audio_iram_RoundWord(value);
        lsf[i]=native_audio_iram_Add16(fraction,index*256);
    }
}

FN(native_audio_iram_PitchFilter)
void native_audio_iram_PitchFilter(short *excitation,int lag,int fraction)
{
    const short *history=excitation-(short)lag;
    const short *coeff=SPEECH_TABLE(pitch_interpolation);
    int phase=native_audio_iram_Left16(native_audio_iram_Negate16(fraction),1);
    if(phase<0){phase+=6;history--;}
    for(int i=0;i<40;i++){
        int sum=0;
        for(int j=0;j<10;j++){
            sum=native_audio_iram_Add32(sum,product(history[i-j],coeff[6*j+phase]));
            sum=native_audio_iram_Add32(sum,product(history[i+j+1],coeff[6*j+6-phase]));
        }
        excitation[i]=native_audio_iram_RoundWord(sum);
    }
}
