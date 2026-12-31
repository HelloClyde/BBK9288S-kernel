/* SPDX-License-Identifier: Apache-2.0 */
#include "native_settings_text.h"
#include "native_audio_open.h"
#include "native_audio_close_stop.h"
#include "native_audio_play.h"
#include "native_runtime_console.h"
#include "native_runtime.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
_Static_assert(offsetof(native_audio_lyric_tag,CurText)==4 &&
               offsetof(native_audio_lyric_tag,Length)==16,"lyric fragment");

FN(native_settings_PrintMediaText)
int native_settings_PrintMediaText(const native_audio_lyric_tag *tag)
{
    const volatile native_audio_lyric_tag *live=tag;
    unsigned text=native_runtime_malloc((unsigned)live->Length+1u);
    unsigned source=(unsigned)live->CurText;
    native_runtime_memcpy(text,source,(unsigned)live->Length);
    *(volatile unsigned char*)(text+(unsigned)live->Length)=0;
    native_runtime_printf((const char*)BBK_SETTINGS_TEXT(print_format),(const char*)text);
    native_runtime_free(text);
    return 1;
}

FN(native_settings_CloseSample)
int native_settings_CloseSample(int handle,int reason)
{
    (void)reason;
    native_audio_Close(handle);
    return 1;
}

FN(native_settings_PlaySample)
int native_settings_PlaySample(void)
{
    /* Type=-1 requests format detection. The factory only assigns five
     * open fields. Specify zero for its undefined optional stack words. */
    native_audio_open_param open;
    open.Filename=(char*)BBK_SETTINGS_TEXT(sample_file);
    open.Type=-1;
    open.Mode=1;
    open.FinishedProc=native_settings_CloseSample;
    open.LyricProc=native_settings_PrintMediaText;
    open.SamplingRate=0;
    open.DataReqProc=0;
    open.ErrCode=0;
    native_audio_play_param play;
    play.Start=0;
    play.End=0;
    play.Loop=1;
    int handle=native_audio_Open(&open);
    return handle?native_audio_Play(handle,&play):0;
}
