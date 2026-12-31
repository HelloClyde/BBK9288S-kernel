/* SPDX-License-Identifier: Apache-2.0
 * Factory compressed-word packet dispatch and 160-sample PCM output.
 * As in the original, callers supply whole packets, sufficiently large
 * destinations, and an installed IRAM codec. No packet tail is padded
 * or shortened at EOF. The standalone decoder and incremental reader
 * have different counters and input advancement rules.
 */
#include "native_speech_overlay.h"
#include "native_audio_rom.h"
#include <stddef.h>
#include "native_audio_speech.h"
#include "native_runtime.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static inline __attribute__((always_inline))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define REPEATS SPEECH_STATE.repeats
#define LAST_MODE SPEECH_WORD(last_mode)
#define INPUT SPEECH_WORD(input)
#define SIZE SPEECH_WORD(length)
#define POSITION SPEECH_WORD(position)
#include "native_runtime_bytes.h"

typedef struct speech_workspace {
    _Alignas(4) short parameters[102];
    short samples[160];
} speech_workspace;
_Static_assert(sizeof(short)==2 && sizeof(int)==4 &&
               offsetof(speech_workspace,samples)==0xcc &&
               sizeof(speech_workspace)==0x20c,"factory PCM work area");

FN(native_audio_InstallSpeechDecoder)
void native_audio_InstallSpeechDecoder(void)
{
    /* The copy includes all linked code, the reset template and the
     * table image. The caller owns the one-time installation flag. */
    unsigned src=SPEECH_LOAD_START;
    for (unsigned dst=SPEECH_IRAM_START;dst<SPEECH_IRAM_END;++dst) BYTE(dst)=BYTE(src++);
}

FN(native_audio_SpeechOpen)
int native_audio_SpeechOpen(const unsigned char *src,int bytes)
{
    INPUT=(unsigned)src;
    SIZE=(unsigned)bytes;
    POSITION=0;
    REPEATS=0;
    return native_audio_iram_InitSpeech() ? -1 : 0;
}

/* 0209083e is exactly the two-instruction successful close. The caller
 * releases the output buffer separately after this call. */
FN(native_audio_SpeechClose)
int native_audio_SpeechClose(void)
{
    return 0;
}

INLINE void initialize_work(speech_workspace *work,unsigned char *packet,short *length)
{
    (void)native_runtime_memset((unsigned)work->parameters,0,204);
    (void)native_runtime_memset((unsigned)packet,0,14);
    /* Six bytes in the pinned image encode {12,5,0}. */
    (void)native_runtime_memcpy((unsigned)length,BBK_ROM_SPEECH_LENGTHS_PACKET_BYTES,6);
}

INLINE int packet_kind(unsigned char first)
{
    unsigned tag=first&0xc0u;
    if (!tag) return 2;
    return tag==0x40u ? 1 : 0;
}

INLINE void output_frame(speech_workspace *work,int kind,int *mode,int type,unsigned output)
{
    if (type==7) *mode=(int)LAST_MODE;
    else LAST_MODE=(unsigned)*mode;
    if (kind) (void)native_runtime_memset((unsigned)work->parameters,0,204);
    (void)native_audio_iram_SynthesizeSpeech(*mode,&work->parameters[1],type,work->samples);
    (void)native_runtime_memcpy(output,(unsigned)work->samples,320);
}

FN(native_audio_SpeechReadFrame)
int native_audio_SpeechReadFrame(void *out)
{
    speech_workspace work;
    _Alignas(4) unsigned char packet[14];
    _Alignas(4) short length[3];
    int mode=0,type;
    initialize_work(&work,packet,length);
    unsigned position=POSITION;
    if ((int)position>=(int)SIZE) return 0;
    unsigned char first=BYTE(INPUT+position);
    int kind=packet_kind(first);
    if (kind==2) {
        packet[0]=first;
        mode=-1;
        type=7;
        if (!REPEATS) REPEATS=(short)((first&63u)+1);
    } else {
        unsigned base=INPUT;
        unsigned offset=POSITION;
        (void)native_runtime_memcpy((unsigned)packet,base+offset,(unsigned)length[kind]);
        type=native_audio_iram_UnpackSpeech(kind,packet,&mode,&work.parameters[1]);
        REPEATS=1;
    }
    if (REPEATS<=0) return 0;
    output_frame(&work,kind,&mode,type,(unsigned)out);
    short left=(short)(REPEATS-1);
    REPEATS=left;
    if (!left) POSITION+=kind==2 ? 1u : (unsigned)length[kind];
    return 320;
}

FN(native_audio_SpeechDecode)
int native_audio_SpeechDecode(const unsigned char *src,void *out,int bytes)
{
    speech_workspace work;
    _Alignas(4) unsigned char packet[14];
    _Alignas(4) short length[3];
    int mode=0;
    unsigned written=0;
    initialize_work(&work,packet,length);
    if (native_audio_iram_InitSpeech()) return -1;
    for (unsigned pos=0;(int)pos<bytes;) {
        unsigned char first=src[pos];
        int kind=packet_kind(first),type;
        int repeat;
        if (kind==2) {
            packet[0]=first;
            mode=-1;
            repeat=first&63u;
            ++pos;
            type=7;
        } else {
            repeat=0;
            (void)native_runtime_memcpy((unsigned)packet,(unsigned)src+pos,(unsigned)length[kind]);
            type=native_audio_iram_UnpackSpeech(kind,packet,&mode,&work.parameters[1]);
            pos+=(unsigned)length[kind];
        }
        do {
            output_frame(&work,kind,&mode,type,(unsigned)out+written);
            written+=320;
        } while (--repeat>=0);
    }
    return (int)written;
}
