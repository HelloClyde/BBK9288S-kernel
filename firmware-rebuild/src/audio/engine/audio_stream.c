/* SPDX-License-Identifier: Apache-2.0
 * Original audio stream operations at 0208839a, 020886c8..020888b6,
 * 0208892e..0208897e, and 02088a96..02088b26. Driver and application
 * handles differ by one. Record.state values are stored as full words.
 */
#include "native_audio_dispatch_ids.h"
#include "native_audio_stream_dispatch.h"
#include "native_audio_stream_slot.h"
#include "native_audio_stream.h"
#include "native_audio_close_stop.h"
#include "native_subsystems.h"

#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))
#define CODEC_STATUS ((native_codec_status_proc volatile *)NATIVE_AUDIO_RAM_STATUSES_BASE)
#define CODEC_WRITE ((native_audio_codec_write_proc volatile *)NATIVE_AUDIO_RAM_WRITERS_BASE)

AUDIO_FN(native_audio_Seek)
short native_audio_Seek(int handle,long time,int whence)
{
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    volatile native_audio_record64 *record=native_audio_stream_at(index);
    if (record->mode&STREAM_MEMORY) return 0;
    int codec=record->codec;
    if (codec==STREAM_NONE) return 0;
    int playing=record->state==STREAM_RUNNING;
    if (playing) {
        record->state=STREAM_PAUSED;
        (void)native_ros_set_flg(7,1);
    }
    native_audio_media_info info;
    native_codec_status_proc status=CODEC_STATUS[codec];
    (void)status((int)(unsigned)record->decoder,&info);
    /* Original ADD wraps before the signed lower and unsigned upper bound. */
    unsigned position=(unsigned)time;
    if (whence==2) position+=info.dwDuration;
    else if (whence==1) position+=(unsigned)record->position;
    if ((int)position<0) position=0;
    if (position>info.dwDuration) position=info.dwDuration;
    if (playing) record->state=STREAM_READY;
    record->position=(long)position;
    if (playing) {
        record->state=STREAM_READY;
        native_audio_wake_worker();
    }
    return 1;
}

AUDIO_FN(native_audio_Record)
short native_audio_Record(int handle,native_audio_record_param *parameters)
{
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    volatile native_audio_record64 *record=native_audio_stream_at(index);
    if (record->codec==STREAM_NONE || WORD(NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE)==index) return 0;
    record->playback.start_ms=0;
    record->position=0;
    record->playback.loops_remaining=0;
    record->state=STREAM_READY;
    record->playback.end_ms=parameters ? ((volatile native_audio_record_param *)parameters)->Time : 0;
    native_audio_wake_worker();
    return 1;
}

AUDIO_FN(native_audio_Pause)
short native_audio_Pause(int handle)
{
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    volatile native_audio_record64 *record=native_audio_stream_at(index);
    if (record->codec==STREAM_NONE || (record->mode&STREAM_MEMORY)) return 0;
    if (record->state==STREAM_RUNNING) {
        record->state=STREAM_PAUSED;
        (void)native_ros_set_flg(7,1);
        return 1;
    }
    if (record->state!=STREAM_READY) return 0;
    record->state=STREAM_PAUSED;
    return 1;
}

AUDIO_FN(native_audio_Resume)
short native_audio_Resume(int handle)
{
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    volatile native_audio_record64 *record=native_audio_stream_at(index);
    if ((record->mode&STREAM_MEMORY) || record->codec==STREAM_NONE || record->state!=STREAM_PAUSED) return 0;
    record->state=STREAM_READY;
    native_audio_wake_worker();
    return 1;
}

/* Original public slot 9 (0208892e) is exactly ld.w r4,0 followed by ret.
 * No codec call occurs for this firmware's public AudioRead. */
AUDIO_FN(native_audio_Read)
long native_audio_Read(int handle,void *buffer,long length)
{
    (void)handle; (void)buffer; (void)length;
    return 0;
}

AUDIO_FN(native_audio_Write)
long native_audio_Write(int handle,const void *buffer,long length)
{
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    volatile native_audio_record64 *record=native_audio_stream_at(index);
    int codec=record->codec;
    if (codec==STREAM_NONE || record->state!=STREAM_RUNNING) return 0;
    native_audio_codec_write_proc write=CODEC_WRITE[codec];
    return write((int)(unsigned)record->decoder,buffer,length);
}

AUDIO_FN(native_audio_GetMediaInfo)
short native_audio_GetMediaInfo(int handle,native_audio_media_info *info)
{
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    volatile native_audio_record64 *record=native_audio_stream_at(index);
    int codec=record->codec;
    if (codec==STREAM_NONE) return 0;
    native_codec_status_proc status=CODEC_STATUS[codec];
    return (short)status((int)(unsigned)record->decoder,info);
}

AUDIO_FN(native_audio_SetCallBack)
short native_audio_SetCallBack(int handle,int selector,void *callback)
{
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    (void)native_ros_loc_cpu();
    if (selector==NATIVE_AUDIO_FINISH_CALLBACK) native_audio_stream_at(index)->finished=(native_audio_finish_proc)callback;
    else if (selector==NATIVE_AUDIO_LYRIC_CALLBACK) {
        /* Keep byte addressing for the second selector. Using the same
         * array expression twice makes this C33 compiler merge the
         * two volatile stores through a longer offset-selection path. */
        volatile native_audio_record64 *record=(volatile native_audio_record64 *)AUDIO_STREAM_ADDR(index);
        record->lyric_changed=(native_audio_lyric_proc)callback;
    }
    else {
        (void)native_ros_unl_cpu();
        return 0;
    }
    (void)native_ros_unl_cpu();
    return 1;
}
