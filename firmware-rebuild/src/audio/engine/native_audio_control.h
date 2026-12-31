/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_CONTROL_H
#define NATIVE_AUDIO_CONTROL_H
#include <stddef.h>
#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
#include "Audio.h"
typedef AUDIOSTATUS native_audio_status;
#else
typedef struct tagAUDIOSTATUS {
    short IsRunning,PlayStatus;
    long TotalTime,CurrentTime,BitRate,SamplingRate;
    short IsVBR,IsStereo;
} native_audio_status;
#endif
_Static_assert(sizeof(native_audio_status)==24,"native SDK AUDIOSTATUS24");
_Static_assert(offsetof(native_audio_status,CurrentTime)==8 && offsetof(native_audio_status,BitRate)==12 &&
               offsetof(native_audio_status,SamplingRate)==16 && offsetof(native_audio_status,IsVBR)==20 &&
               offsetof(native_audio_status,IsStereo)==22,"native status offsets");
short native_audio_GetStatus(int handle,native_audio_status *status);
short native_audio_CloseAll(void);
void native_audio_ReleaseScratchBuffers(void);
void native_audio_ForceHardwareIdle(void);
void native_audio_ShutdownStep(void);
void native_audio_SetHardwareMode(unsigned mode);
void native_audio_ControlDelay(unsigned raw_units);
/* Eight actual Close and eight Status producers take signed integer codec
 * handles and return full R4 words. Upper consumers ignore these words;
 * their call types must still match the real producers. Status suppliers
 * copy64 bytes into the historical68-byte scratch. The vector-table writer
 * and active worker lifetime remain separate recovery obligations. */
typedef union {unsigned words[17];unsigned char bytes[68];} native_codec_status68;
typedef int (*native_codec_status_proc)(int,void *);
typedef int (*native_codec_close_proc)(int);
typedef int (*native_audio_finish_proc)(int,int);
struct tagLYRICTAG;
typedef int (*native_audio_lyric_proc)(const struct tagLYRICTAG *);

/* The SDK also assigns 2 to data requests. The stock SetCallBack
 * accepts only these two selectors and rejects all others. */
enum native_audio_callback_selector {
    NATIVE_AUDIO_FINISH_CALLBACK=0, NATIVE_AUDIO_LYRIC_CALLBACK=1
};
#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
_Static_assert(NATIVE_AUDIO_FINISH_CALLBACK==CALLBACK_FINISH &&
               NATIVE_AUDIO_LYRIC_CALLBACK==CALLBACK_LYRIC &&
               CALLBACK_DATAREQ==2,"Audio.h callback selectors");
#endif

/* Request times are signed milliseconds. Remaining loops are unsigned:
 * Play consumes a positive count once; a nonpositive request means
 * repeat until stopped. The recorder uses the rate supplied at Open. */
#define AUDIO_REPEAT_FOREVER (~0u)
#define AUDIO_NO_PENDING_TEXT 0x7fffffffL
typedef struct {
    long start_ms, end_ms;
    unsigned loops_remaining, requested_rate;
} native_audio_playback_window;
typedef struct {
    long due_ms;
    const struct tagLYRICTAG *tag;
} native_audio_pending_text;
_Static_assert(sizeof(native_audio_playback_window)==16 &&
               sizeof(native_audio_pending_text)==8,"stream timing layout");

/* Ten records are shared by the caller and worker. Keep each
 * mutable field volatile at the point where the record is accessed. */
typedef struct {
    void *decoder;
    int codec;
    unsigned mode,state;
    long position;
    native_audio_playback_window playback;
    unsigned owns_scratch;
    native_audio_pending_text pending;
    native_audio_finish_proc finished;
    native_audio_lyric_proc lyric_changed;
    long bit_rate;
    unsigned end_byte_offset;
} native_audio_record64;
_Static_assert(offsetof(native_audio_record64,playback.start_ms)==20 &&
               offsetof(native_audio_record64,playback.end_ms)==24 &&
               offsetof(native_audio_record64,playback.loops_remaining)==28 &&
               offsetof(native_audio_record64,playback.requested_rate)==32 &&
               offsetof(native_audio_record64,owns_scratch)==36 &&
               offsetof(native_audio_record64,pending.due_ms)==40 &&
               offsetof(native_audio_record64,pending.tag)==44 &&
               offsetof(native_audio_record64,lyric_changed)==52 &&
               offsetof(native_audio_record64,end_byte_offset)==60,"shared stream fields");
_Static_assert(sizeof(native_audio_record64)==64 && offsetof(native_audio_record64,finished)==48 && offsetof(native_audio_record64,bit_rate)==56,"native stream64 producer layout");
#endif
