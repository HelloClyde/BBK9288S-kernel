/* SPDX-License-Identifier: Apache-2.0
 * Original 20882A4/208897E/208A120/208A916/208AA30/208A8AA/208AAC2.
 * Codec vectors and user callbacks are real calls, never substituted MMIO
 * leaves. Active codec suppliers, the true audio worker, and physical timing
 * still require separate closure and are guarded in current scoped tests.
 */
#include "native_audio_control.h"
#include "native_runtime.h"
int native_ros_set_flg(int,unsigned);
unsigned native_runtime_map_divide(unsigned,unsigned);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))
#define BYTE(a) (*(volatile unsigned char *)(unsigned)(a))
#define HALF(a) (*(volatile unsigned short *)(unsigned)(a))
#define STREAMS ((volatile native_audio_record64 *)0x231962cu)
#define STATUS_TABLE ((const volatile native_codec_status_proc *)0x23199c8u)
#define CLOSE_TABLE ((const volatile native_codec_close_proc *)0x2319908u)
FN(native_audio_ControlDelay)
void native_audio_ControlDelay(unsigned raw_units)
{
    /* Original entry explicitly truncates R6 before either loop. A narrow
     * formal parameter alone lets the C33 compiler assume zero extension. */
    unsigned units=(unsigned short)raw_units;
    for(unsigned outer=0;outer<units;++outer)
        for(volatile unsigned short inner=0;inner<4000u;++inner){}
}
FN(native_audio_ShutdownStep)
void native_audio_ShutdownStep(void)
{
    unsigned count=WORD(0x2319a4cu)+1u;
    WORD(0x2319a4cu)=count;
    if((int)count<=3)return;
    BYTE(0x481a6u)&=(unsigned char)~1u;
    BYTE(0x4014bu)&=(unsigned char)~8u;
    WORD(0x2319a4cu)=0;WORD(0x2319a48u)=0;WORD(0x2319a38u)=0;
    BYTE(0x300f46u)&=(unsigned char)~128u;
    native_audio_ControlDelay(100);
    BYTE(0x300022u)|=16u;native_audio_ControlDelay(100);
    BYTE(0x300020u)&=(unsigned char)~4u;
    BYTE(0x300020u)&=(unsigned char)~1u;
    BYTE(0x300020u)&=(unsigned char)~2u;
    BYTE(0x300046u)=64;
    BYTE(0x402dcu)&=0xf1u;
    BYTE(0x402dfu)&=(unsigned char)~8u;
    BYTE(0x402ddu)&=0xf9u;
    BYTE(0x402deu)|=6u;
}
FN(native_audio_ForceHardwareIdle)
void native_audio_ForceHardwareIdle(void)
{
    if(!WORD(0x2319a48u))return;
    BYTE(0x481a6u)&=(unsigned char)~1u;
    BYTE(0x4014bu)&=(unsigned char)~8u;
    WORD(0x2319a4cu)=4;native_audio_ShutdownStep();
}
FN(native_audio_SetHardwareMode)
void native_audio_SetHardwareMode(unsigned mode)
{
    if(mode&1u){
        HALF(0x481a2u)=0xf42u;BYTE(0x481a6u)|=2u;
        if((BYTE(0x300f46u)&1u)&&(BYTE(0x300022u)&16u)){
            BYTE(0x300022u)&=(unsigned char)~16u;native_audio_ControlDelay(200);
        }
        BYTE(0x300f46u)|=128u;
    }else if(mode&2u){
        HALF(0x481a2u)=(unsigned short)native_runtime_map_divide(0x5a4d11u,WORD(0x2319a3cu));
        BYTE(0x481a6u)|=2u;BYTE(0x300f46u)&=(unsigned char)~128u;
        native_audio_ControlDelay(100);BYTE(0x300022u)|=16u;native_audio_ControlDelay(100);
    }else{
        HALF(0x481a2u)=0x2dc6u;BYTE(0x481a6u)|=2u;
        WORD(0x2319a4cu)=0;WORD(0x2319a48u)=1;
        BYTE(0x4014bu)|=8u;BYTE(0x481a6u)|=1u;
    }
}
FN(native_audio_ReleaseScratchBuffers)
void native_audio_ReleaseScratchBuffers(void)
{
    if(!WORD(0x23918f4u))return;
    if(WORD(0x2319a04u)){native_runtime_free(WORD(0x2319a04u));WORD(0x2319a04u)=0;}
    if(WORD(0x2319a00u)){native_runtime_free(WORD(0x2319a00u));WORD(0x2319a00u)=0;}
    if(WORD(0x2319a14u)){native_runtime_free(WORD(0x2319a14u));WORD(0x2319a14u)=0;}
    if(WORD(0x2319a18u)){native_runtime_free(WORD(0x2319a18u));WORD(0x2319a18u)=0;}
    if(WORD(0x2319a1cu)){native_runtime_free(WORD(0x2319a1cu));WORD(0x2319a1cu)=0;}
    if(WORD(0x2319a20u)){native_runtime_free(WORD(0x2319a20u));WORD(0x2319a20u)=0;}
    WORD(0x23918f4u)=0;
}
FN(native_audio_GetStatus)
short native_audio_GetStatus(int handle,native_audio_status *status)
{
    if((unsigned)handle>10u)return 0;
    if(!handle){
        unsigned index=0;
        while(index<10u&&STREAMS[index].codec==-1)++index;
        status->IsRunning=index<10u;return 1;
    }
    unsigned index=(unsigned)handle-1u;
    volatile native_audio_record64 *record=STREAMS+index;
    int codec=record->codec;if(codec==-1)return 0;
    native_codec_status68 decoded;
    (void)STATUS_TABLE[codec]((int)(unsigned)record->decoder,&decoded);
    status->IsRunning=1;status->SamplingRate=record->sampling_rate;
    status->IsStereo=decoded.bytes[17]>1u;status->IsVBR=decoded.bytes[18];
    status->PlayStatus=(short)record->state;status->BitRate=(long)decoded.words[3];
    status->TotalTime=(long)decoded.words[1];
    if(record->state==2u&&!WORD(0x23198c4u))status->CurrentTime=(long)WORD(0x23198b8u);
    else status->CurrentTime=record->position;
    if(codec!=5&&status->CurrentTime>status->TotalTime)status->CurrentTime=status->TotalTime;
    return 1;
}
FN(native_audio_CloseAll)
short native_audio_CloseAll(void)
{
    while(WORD(0x23198acu)!=0xffffffffu){
        unsigned active=WORD(0x23198acu);STREAMS[active].state=3;
        int flag=((STREAMS[active].mode&8u)&&WORD(0x23198b4u))?6:7;
        (void)native_ros_set_flg(flag,1);
    }
    for(unsigned index=0;index<10u;++index){
        volatile native_audio_record64 *record=STREAMS+index;
        if(record->codec==-1)continue;
        native_audio_finish_proc finished=record->finished;
        if((unsigned)finished>0x2000000u){(void)finished((int)index+1,1);continue;}
        if(record->owns_scratch)native_audio_ReleaseScratchBuffers();
        (void)CLOSE_TABLE[record->codec]((int)(unsigned)record->decoder);
        record->codec=-1;WORD(0x23198d8u)=WORD(0x23198d8u)-1u;
    }
    native_audio_SetHardwareMode(0);native_audio_ForceHardwareIdle();return 1;
}
