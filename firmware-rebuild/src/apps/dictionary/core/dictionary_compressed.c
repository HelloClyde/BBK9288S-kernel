/* SPDX-License-Identifier: Apache-2.0
 * Dictionary PCM stream from compressed bank packets, 0205ea3e..0205ebd0.
 * Installation, open parameters and the frame loop use factory globals. */
#include "native_iram_layout.h"
#include "native_dictionary_speech_ram.h"
#include "native_runtime.h"
#include "native_audio_speech.h"
#include "native_audio_input.h"
#include "native_audio_open_param.h"
#include "native_audio_play.h"
#include "native_audio_close_stop.h"
int native_audio_Open(native_audio_open_param *);
void native_gui_connection_MaskTouchTransition(void);
void native_gui_event_AcknowledgeTouch(void);

#define W(a) (*(volatile unsigned *)(a))
#define INSTALLED BBK_RETAINED.dictionary_installed
#define OFFSET W(BBK_DICT_SPEECH(offset))
#define COUNT W(BBK_DICT_SPEECH(bytes))
#define PCM W(BBK_DICT_SPEECH(pcm))
#define PARAM ((native_audio_open_param *)BBK_DICT_SPEECH(parameters))
#define STREAM W(BBK_DICT_SPEECH(stream))

/* R6 carries the PCM destination. The first save is on the IRAM
 * stack. R4 holds the caller SP until the register save. The stack
 * checker pins the two publications, SP restore and compiler RET. */
__attribute__((used,noinline,section(".cpu_native_dictionary_SpeechFrame")))
void native_dictionary_SpeechFrame(void *output)
{
    /* The entry is frameless. Capture its actual SP before switching.
     * Store the count while R10 is still scratch, before POPN restores
     * the caller registers. Only the final absolute store must use R15:
     * no cached address survives the POPN and SP restoration. */
    register void *old_sp __asm__("r4")=__builtin_stack_address();
    register unsigned iram_sp __asm__("r5");
    iram_sp=BBK_IRAM_DICTIONARY_SP;
    __asm__ volatile(
        "ld.w %%sp, %0\npushn %%r15\nld.w %%r0, %%ahr\nld.w %%r1, %%alr\npushn %%r1\n"
        :: "r"(iram_sp), "r"(old_sp), "r"(output) : "memory");
    int count=native_audio_SpeechReadFrame(output);
    native_dictionary_speech.bytes=(unsigned)count;
    __asm__ volatile(
        "popn %%r1\nld.w %%ahr, %%r0\nld.w %%alr, %%r1\npopn %%r15\n"
        "ld.w %%sp, %%r4\next %0\next %1\nld.w [%%r15], %%r4\n"
        :: "i"(BBK_DICT_SPEECH(saved_sp)>>13), "i"(BBK_DICT_SPEECH(saved_sp)&8191u) : "memory");
}

__attribute__((used,noinline,section(".c_native_dictionary_PlayCompressedWord")))
int native_dictionary_PlayCompressedWord(const unsigned char *samples,unsigned bytes)
{
    if (!INSTALLED) {
        INSTALLED=1;
        native_audio_InstallSpeechDecoder();
    }
    volatile native_audio_open_param *p=PARAM;
    p->Type=4;
    p->Mode=9;
    p->FinishedProc=0;
    p->LyricProc=0;
    p->SamplingRate=8000;
    PCM=native_runtime_malloc(204800);
    OFFSET=0;
    (void)native_audio_SpeechOpen(samples,(int)bytes);
    STREAM=(unsigned)native_audio_Open(PARAM);
    if (!STREAM) {
        native_runtime_free(PCM);
        return 0;
    }
    (void)native_audio_Play((int)STREAM,0);
    native_gui_connection_MaskTouchTransition();
    int result=1;
    for (;;) {
        unsigned char first=(unsigned char)native_audio_SampleInputBits();
        unsigned pcm=PCM;
        native_dictionary_SpeechFrame((void *)(pcm+OFFSET));
        unsigned char second=(unsigned char)native_audio_SampleInputBits();
        if (first==second && first==0x2fu) {
            result=0;
            break;
        }
        if (COUNT&1u) {
            --COUNT;
            break;
        }
        if ((int)COUNT<=0) break;
        /* The image repeats the same offset at 11200; no wrap to zero. */
        unsigned offset=OFFSET;
        if (offset==11200u) OFFSET=offset;
        pcm=PCM;
        offset=OFFSET;
        int handle=(int)STREAM;
        (void)native_audio_Write(handle,(const void *)(pcm+offset),(long)COUNT);
    }
    native_gui_event_AcknowledgeTouch();
    (void)native_audio_Close((int)STREAM);
    (void)native_audio_SpeechClose();
    native_runtime_free(PCM);
    return result;
}

__attribute__((used,aligned(4),section(".bss.native_dictionary_speech")))
__typeof__(native_dictionary_speech) native_dictionary_speech;
_Static_assert(sizeof(native_dictionary_speech)==52,"native_dictionary_speech extent");
