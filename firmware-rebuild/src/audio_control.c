/* SPDX-License-Identifier: Apache-2.0
 * Original 20882A4/208897E/208A120/208A916/208AA30/208A8AA/208AAC2.
 * Codec vectors and user callbacks are real calls, never substituted MMIO
 * leaves. Active codec suppliers, the true audio worker, and physical timing
 * still require separate closure and are guarded in current scoped tests.
 */
#include "native_ros_flag_calls.h"
#include "native_audio_dispatch_ids.h"
#include "native_audio_status_buffer.h"
#include "native_audio_registers.h"
#include "native_boot_io.h"
#include "native_audio_ram.h"
#include "native_audio_control.h"
#include "native_runtime.h"
#include "native_runtime_integer.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))
#define BYTE(a) (*(volatile unsigned char *)(unsigned)(a))
#define HALF(a) (*(volatile unsigned short *)(unsigned)(a))
#define STREAMS ((volatile native_audio_record64 *)NATIVE_AUDIO_RAM_STREAMS_BASE)
#define STATUS_TABLE ((const volatile native_codec_status_proc *)NATIVE_AUDIO_RAM_STATUSES_BASE)
#define CLOSE_TABLE ((const volatile native_codec_close_proc *)NATIVE_AUDIO_RAM_CLOSERS_BASE)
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
    unsigned count=WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTDOWN_COUNT)+1u;
    WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTDOWN_COUNT)=count;
    if((int)count<=3)return;
    C33_TIMERS[4].control&=(unsigned char)~1u;
    C33_CLOCKS[11]&=(unsigned char)~8u;
    WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTDOWN_COUNT)=0;WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTTING_DOWN)=0;WORD(NATIVE_AUDIO_RAM_DRIVER_ENABLED)=0;
    BBK_RAIL_OUTPUT[6]&=(unsigned char)~128u;
    native_audio_ControlDelay(100);
    BBK_IO_LATCHES[2]|=16u;native_audio_ControlDelay(100);
    BBK_IO_LATCHES[0]&=(unsigned char)~4u;
    BBK_IO_LATCHES[0]&=(unsigned char)~1u;
    BBK_IO_LATCHES[0]&=(unsigned char)~2u;
    BBK_IO_SELECTORS[6]=64;
    C33_PORTS.pins[12]&=0xf1u;
    C33_PORTS.pins[15]&=(unsigned char)~8u;
    C33_PORTS.pins[13]&=0xf9u;
    C33_PORTS.pins[14]|=6u;
}
FN(native_audio_ForceHardwareIdle)
void native_audio_ForceHardwareIdle(void)
{
    if(!WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTTING_DOWN))return;
    C33_TIMERS[4].control&=(unsigned char)~1u;
    C33_CLOCKS[11]&=(unsigned char)~8u;
    WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTDOWN_COUNT)=4;native_audio_ShutdownStep();
}
FN(native_audio_SetHardwareMode)
void native_audio_SetHardwareMode(unsigned mode)
{
    if(mode&1u){
        C33_TIMERS[4].second=0xf42u;C33_TIMERS[4].control|=2u;
        if((BBK_RAIL_OUTPUT[6]&1u)&&(BBK_IO_LATCHES[2]&16u)){
            BBK_IO_LATCHES[2]&=(unsigned char)~16u;native_audio_ControlDelay(200);
        }
        BBK_RAIL_OUTPUT[6]|=128u;
    }else if(mode&2u){
        C33_TIMERS[4].second=(unsigned short)native_runtime_map_divide(0x5a4d11u,WORD(NATIVE_AUDIO_RAM_DRIVER_RATE));
        C33_TIMERS[4].control|=2u;BBK_RAIL_OUTPUT[6]&=(unsigned char)~128u;
        native_audio_ControlDelay(100);BBK_IO_LATCHES[2]|=16u;native_audio_ControlDelay(100);
    }else{
        C33_TIMERS[4].second=0x2dc6u;C33_TIMERS[4].control|=2u;
        WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTDOWN_COUNT)=0;WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTTING_DOWN)=1;
        C33_CLOCKS[11]|=8u;C33_TIMERS[4].control|=1u;
    }
}
FN(native_audio_ReleaseScratchBuffers)
void native_audio_ReleaseScratchBuffers(void)
{
    if(!WORD(BBK_IO_STORAGE_LYRIC_LOADED))return;
    if(WORD(NATIVE_AUDIO_RAM_LYRIC_TEXT)){native_runtime_free(WORD(NATIVE_AUDIO_RAM_LYRIC_TEXT));WORD(NATIVE_AUDIO_RAM_LYRIC_TEXT)=0;}
    if(WORD(NATIVE_AUDIO_RAM_LYRIC_TAGS)){native_runtime_free(WORD(NATIVE_AUDIO_RAM_LYRIC_TAGS));WORD(NATIVE_AUDIO_RAM_LYRIC_TAGS)=0;}
    if(WORD(NATIVE_AUDIO_RAM_LYRIC_ARTIST)){native_runtime_free(WORD(NATIVE_AUDIO_RAM_LYRIC_ARTIST));WORD(NATIVE_AUDIO_RAM_LYRIC_ARTIST)=0;}
    if(WORD(NATIVE_AUDIO_RAM_LYRIC_TITLE)){native_runtime_free(WORD(NATIVE_AUDIO_RAM_LYRIC_TITLE));WORD(NATIVE_AUDIO_RAM_LYRIC_TITLE)=0;}
    if(WORD(NATIVE_AUDIO_RAM_LYRIC_ALBUM)){native_runtime_free(WORD(NATIVE_AUDIO_RAM_LYRIC_ALBUM));WORD(NATIVE_AUDIO_RAM_LYRIC_ALBUM)=0;}
    if(WORD(NATIVE_AUDIO_RAM_LYRIC_AUTHOR)){native_runtime_free(WORD(NATIVE_AUDIO_RAM_LYRIC_AUTHOR));WORD(NATIVE_AUDIO_RAM_LYRIC_AUTHOR)=0;}
    WORD(BBK_IO_STORAGE_LYRIC_LOADED)=0;
}
FN(native_audio_GetStatus)
short native_audio_GetStatus(int handle,native_audio_status *status)
{
    if((unsigned)handle>10u)return 0;
    if(!handle){
        unsigned index=0;
        while(index<10u&&STREAMS[index].codec==STREAM_NONE)++index;
        status->IsRunning=index<10u;return 1;
    }
    unsigned index=(unsigned)handle-1u;
    volatile native_audio_record64 *record=STREAMS+index;
    int codec=record->codec;if(codec==STREAM_NONE)return 0;
    native_audio_status_buffer decoded;
    (void)STATUS_TABLE[codec]((int)(unsigned)record->decoder,&decoded);
    status->IsRunning=1;status->BitRate=record->bit_rate;
    status->IsStereo=decoded.info.bChannels>1u;status->IsVBR=decoded.info.bIsVBR;
    status->PlayStatus=(short)record->state;status->SamplingRate=(long)decoded.info.dwSampleRate;
    status->TotalTime=(long)decoded.info.dwDuration;
    if(record->state==STREAM_RUNNING&&!WORD(NATIVE_AUDIO_RAM_TASK_STATE_PREROLL))status->CurrentTime=(long)WORD(NATIVE_AUDIO_RAM_TASK_STATE_ELAPSED);
    else status->CurrentTime=record->position;
    if(codec!=STREAM_ADP&&status->CurrentTime>status->TotalTime)status->CurrentTime=status->TotalTime;
    return 1;
}
FN(native_audio_CloseAll)
short native_audio_CloseAll(void)
{
    while(WORD(NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE)!=0xffffffffu){
        unsigned active=WORD(NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE);STREAMS[active].state=STREAM_PAUSED;
        int flag=((STREAMS[active].mode&STREAM_MEMORY)&&WORD(NATIVE_AUDIO_RAM_TASK_STATE_WAITERS))?6:7;
        (void)native_ros_set_flg(flag,1);
    }
    for(unsigned index=0;index<10u;++index){
        volatile native_audio_record64 *record=STREAMS+index;
        if(record->codec==STREAM_NONE)continue;
        native_audio_finish_proc finished=record->finished;
        if((unsigned)finished>0x2000000u){(void)finished((int)index+1,1);continue;}
        if(record->owns_scratch)native_audio_ReleaseScratchBuffers();
        (void)CLOSE_TABLE[record->codec]((int)(unsigned)record->decoder);
        record->codec=STREAM_NONE;WORD(NATIVE_AUDIO_RAM_TASK_STATE_COUNT)=WORD(NATIVE_AUDIO_RAM_TASK_STATE_COUNT)-1u;
    }
    native_audio_SetHardwareMode(0);native_audio_ForceHardwareIdle();return 1;
}
