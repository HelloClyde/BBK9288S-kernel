#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#include "native_audio_rom.h"
/* SPDX-License-Identifier: Apache-2.0
 * Speech postfilter, line-spectral reconstruction and pitch controls.
 * ROM tables are the existing firmware tables selected by codec mode. */
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static __attribute__((always_inline)) inline
INLINE int triple(int v)
{
    return native_audio_iram_Add16(v,native_audio_iram_Add16(v,v));
}
INLINE int product(int a,int b)
{
    return (int)((unsigned)((short)a*(short)b)<<1);
}

FN(native_audio_iram_SmoothGain)
int native_audio_iram_SmoothGain(int mode,int gain,const short *reference,const short *lsf)
{
    (void)mode;
    short *history=SPEECH_VECTOR(smoothing);
    native_audio_iram_Copy16(history+1,history,6);
    history[6]=gain;
    int distance=0;
    for(int i=0;i<10;i++){
        int difference=native_audio_iram_Abs16(native_audio_iram_Sub16(lsf[i],reference[i]));
        int topShift=native_audio_iram_Normalize16(difference)-1;
        int top=native_audio_iram_Left16(difference,topShift);
        int bottomShift=native_audio_iram_Normalize16(lsf[i]);
        int bottom=native_audio_iram_Left16(lsf[i],bottomShift);
        int ratio=native_audio_iram_RatioQ15(top,bottom);
        int scaled=native_audio_iram_Right16(ratio,2+topShift-bottomShift);
        distance=native_audio_iram_Add16(distance,scaled);
    }
    if(distance>5325)SPEECH_STATE.smoothing[7]=native_audio_iram_Add16(SPEECH_STATE.smoothing[7],1);
    else SPEECH_STATE.smoothing[7]=0;
    if(native_audio_iram_Sub16(SPEECH_STATE.smoothing[7],10)>0)SPEECH_STATE.smoothing[8]=0;
    int delta=distance>3277?distance-3277:0;
    int weight=delta>2048?8192:delta*4;
    if(native_audio_iram_Sub16(SPEECH_STATE.smoothing[8],40)<0 || distance>5325)weight=8192;
    unsigned acc=0;
    for(int i=2;i<7;i++)acc+=(unsigned)(history[i]*6554);
    int mean=native_audio_iram_RoundWord((int)(acc<<1));
    unsigned mix=(unsigned)(weight*(short)gain)+(unsigned)((8192-weight)*mean);
    int result=native_audio_iram_RoundWord(native_audio_iram_Left32((int)(mix<<1),2));
    SPEECH_STATE.smoothing[8]=native_audio_iram_Add16(SPEECH_STATE.smoothing[8],1);
    return result;
}

FN(native_audio_iram_DecodePitch)
void native_audio_iram_DecodePitch(int index,int lower,int upper,int relative,int previous,
                                  short *lag,short *fraction,int compact)
{
    int value=(short)index,base=(short)previous;
    if(!(short)relative){
        if(native_audio_iram_Sub16(value,197)<0){
            int step=native_audio_iram_ProductQ15(native_audio_iram_Add16(value,2),10923);
            *lag=native_audio_iram_Add16(step,19);
            *fraction=native_audio_iram_Add16(native_audio_iram_Sub16(value,triple(*lag)),58);
        }else{
            *lag=native_audio_iram_Sub16(value,112);
            *fraction=0;
        }
        return;
    }
    if(!(short)compact){
        int step=native_audio_iram_ProductQ15(native_audio_iram_Add16(value,2),10923)-1;
        *lag=native_audio_iram_Add16(step,lower);
        *fraction=native_audio_iram_Sub16(native_audio_iram_Sub16(value,2),triple(step));
        return;
    }
    if(native_audio_iram_Sub16(native_audio_iram_Sub16(base,lower),5)>0)
        base=native_audio_iram_Add16(lower,5);
    if(native_audio_iram_Sub16(native_audio_iram_Sub16(upper,base),4)>0)
        base=native_audio_iram_Sub16(upper,4);
    if(native_audio_iram_Sub16(value,4)<0){
        *lag=native_audio_iram_Add16(native_audio_iram_Sub16(base,5),value);
        *fraction=0;
    }else if(value<12){
        int step=native_audio_iram_ProductQ15(value-5,10923)-1;
        *lag=native_audio_iram_Add16(step,base);
        *fraction=native_audio_iram_Sub16(value-9,triple(step));
    }else{
        *lag=native_audio_iram_Add16(native_audio_iram_Add16(value-12,base),1);
        *fraction=0;
    }
}

FN(native_audio_iram_DecodeSpectral)
void native_audio_iram_DecodeSpectral(int mode,const short *indices,short *out)
{
    short residual[10],lsf[10];
    short *history=SPEECH_VECTOR(spectral_errors);
    const short *mean=(const short *)((int)BBK_ROM_SPEECH_BOOKS_MEAN);
    const short *coefficient=(const short *)((int)BBK_ROM_SPEECH_BOOKS_COEFFICIENTS);
    int kind=(short)mode;
    const short *a=(const short *)((int)BBK_ROM_SPEECH_BOOKS_FIRST)+triple(indices[0]);
    int middle=kind?indices[1]:native_audio_iram_Left16(indices[1],1);
    const short *b=(const short *)((int)BBK_ROM_SPEECH_BOOKS_MIDDLE)+triple(middle);
    const short *c=(const short *)(kind?((int)BBK_ROM_SPEECH_BOOKS_THIRD_WIDE):((int)BBK_ROM_SPEECH_BOOKS_THIRD_NARROW))+native_audio_iram_Left16(indices[2],2);
    for(int i=0;i<3;i++){residual[i]=a[i];residual[i+3]=b[i];}
    for(int i=0;i<4;i++)residual[6+i]=c[i];
    int predicted=native_audio_iram_Sub16(kind,1)!=0;
    for(int i=0;i<10;i++){
        int value=history[i];
        if(predicted)value=native_audio_iram_ProductQ15(value,coefficient[i]);
        int prior=native_audio_iram_Add16(mean[i],value);
        lsf[i]=native_audio_iram_Add16(residual[i],prior);
        history[i]=residual[i];
    }
    native_audio_iram_SeparateSpectral(lsf,205,10);
    native_audio_iram_Copy16(lsf,SPEECH_VECTOR(past_lsf),10);
    native_audio_iram_SpectralCosine(lsf,out,10);
}

FN(native_audio_iram_PhaseDispersion)
void native_audio_iram_PhaseDispersion(short *excitation,int codeGain,int pitchGain,short *innovation,
                                      int pitchFactor,int shift)
{
    short *history=SPEECH_VECTOR(dispersion_state);
    int gain=(short)codeGain,pitch=(short)pitchGain;
    for(int i=4;i>0;i--)history[i]=history[i-1];
    history[0]=pitch;
    int mode=2;
    if(native_audio_iram_Sub16(pitch,14746)<0)mode=native_audio_iram_Sub16(pitch,9830)>0;
    int limit=native_audio_iram_RoundWord(native_audio_iram_Left32(SPEECH_STATE.dispersion_state[6]*32768,2));
    if(native_audio_iram_Sub16(gain,limit)>0)SPEECH_STATE.dispersion_state[7]=2;
    else if(SPEECH_STATE.dispersion_state[7]>0)SPEECH_STATE.dispersion_state[7]=SPEECH_STATE.dispersion_state[7]-1;
    if(!SPEECH_STATE.dispersion_state[7]){
        int low=0;
        for(int i=0;i<5;i++)if(native_audio_iram_Sub16(history[i],9830)<0)low++;
        if(low>2)mode=0;
    }
    if(native_audio_iram_Sub16(mode,native_audio_iram_Add16(SPEECH_STATE.dispersion_state[5],1))>0 && !SPEECH_STATE.dispersion_state[7])mode--;
    if(mode<2 && SPEECH_STATE.dispersion_state[7]>0)mode++;
    if(native_audio_iram_Sub16(gain,10)<0)mode=2;
    SPEECH_STATE.dispersion_state[5]=mode;
    SPEECH_STATE.dispersion_state[6]=gain;
    if(mode<2){
        short original[40],positions[40];
        int count=0;
        for(int i=0;i<40;i++){
            if(innovation[i])positions[count++]=i;
            original[i]=innovation[i];
            innovation[i]=0;
        }
        const short *table=mode?SPEECH_TABLE(dispersion_mid):SPEECH_TABLE(dispersion_low);
        for(int k=0;k<count;k++){
            int pulse=positions[k],position=pulse;
            for(int j=0;j<40;j++){
                int term=native_audio_iram_ProductQ15(original[pulse],table[j]);
                innovation[position]=native_audio_iram_Add16(innovation[position],term);
                if(++position==40)position=0;
            }
        }
    }
    for(int i=0;i<40;i++){
        int sum=native_audio_iram_Add32(product(excitation[i],pitchFactor),product(innovation[i],gain));
        excitation[i]=native_audio_iram_RoundWord(native_audio_iram_Left32(sum,shift));
    }
}

/* Two stock helpers found between the active playback slots.
 * No direct factory CALL reaches either entry in this image. */
FN(native_audio_iram_Residual)
void native_audio_iram_Residual(const short *coeff,const short *input,short *output)
{
    short saved[11];
    native_audio_iram_Copy16(coeff,saved,11);
    for(int i=0;i<40;i++){
        unsigned sum=0;
        for(int j=0;j<11;j++)sum+=(unsigned)(saved[j]*input[i-j]);
        output[i]=native_audio_iram_RoundWord(native_audio_iram_Left32((int)(sum<<1),3));
    }
}

FN(native_audio_iram_WeightLpc)
void native_audio_iram_WeightLpc(const short *coeff,const short *weights,short *output)
{
    output[0]=coeff[0];
    for(int i=1;i<=10;i++)
        output[i]=native_audio_iram_RoundWord(product(coeff[i],weights[i-1]));
}
