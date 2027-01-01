/* SPDX-License-Identifier: Apache-2.0
 * Original 02087cd8..0208815e, complete 408-instruction owned CFG.
 * All eight factories and parser suppliers are direct C calls. The active
 * worker still supplies Close and Status vectors in RAM.
 */
#include "native_audio_codec_list.h"
#include "native_audio_status_buffer.h"
#include "native_audio_stream_dispatch.h"
#include "native_audio_ram.h"
#include "native_audio_open.h"

#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define OPEN_WORD(a) (*(volatile unsigned *)(a))
#define OPEN_RECORD(i) ((volatile native_audio_record64 *)(AUDIO_STREAM_ADDR(i)))
#define OPEN_CLOSE(i) (*(native_codec_close_proc volatile *)(NATIVE_AUDIO_RAM_CLOSERS_BASE+(unsigned)(i)*4u))
#define OPEN_STATUS(i) (*(native_codec_status_proc volatile *)(NATIVE_AUDIO_RAM_STATUSES_BASE+(unsigned)(i)*4u))

/* Original frame shares these lifetimes; the status68 tail overlaps the
 * later container header. In class2 SP instructions a single EXT is a byte
 * displacement, not the no-EXT word index: original locals are at 260/264/
 * 268/272 bytes, not 16/32/48/64. The parser occupies 100 bytes,
 * including the final word at offset 256 before the index at 260. */
typedef union {
    unsigned char bytes[260];
    native_audio_open_param defaults;
    struct { unsigned char pad[32]; native_audio_status_buffer value; } status;
    struct { unsigned char pad[96]; unsigned char value[64]; } header;
    struct { unsigned char pad[160]; native_audio_blm value; } parser;
} native_audio_open_work;
_Static_assert(sizeof(native_audio_open_work)==260 && offsetof(native_audio_open_work,status.value)==32 &&
               offsetof(native_audio_open_work,header.value)==96 && offsetof(native_audio_open_work,parser.value)==160,"original shared work area");

static const char container_read_mode[]="rbf"; /* 0224eba0 incl. fourth byte NUL */
static const char lyric_extension[]="lrc";     /* 0224eba8; original has no dot */

AUDIO_FN(native_audio_Open)
int native_audio_Open(native_audio_open_param *parameters)
{
    native_audio_open_work work;
    /* Form the default-record address before CheckBattery. In the C33
     * backend a late frame ADD can replace the flags tested by the
     * low-voltage branch. No field of the record is accessed here. */
    native_audio_open_param *volatile defaults=&work.defaults;
    volatile native_audio_open_param *live=parameters;
    volatile native_audio_record64 *record;
    unsigned index,value;
    const native_audio_lyric_tag *cursor;
    int type,decoder;

    /* 7cdc..7cf8: a low-voltage rejection updates only caller ErrCode.
     * The global error word is deliberately not written on this path. */
    if (!native_gui_power_CheckBattery()) {
        if (live) live->ErrCode=8;
        return 0;
    }
    if (!live) {
        /* Original 7cfe..7d04 initializes only these four fields. Other
         * fallback bytes retain the caller's stack contents; factory ABI
         * and this partially initialized legacy path remain review items. */
        live=defaults;
        live->Type=0;
        live->Mode=STREAM_PLAYBACK|STREAM_MEMORY;
        live->LyricProc=0;
        live->FinishedProc=0;
    }
    if (OPEN_WORD(NATIVE_AUDIO_RAM_TASK_STATE_COUNT)==10u) {
        OPEN_WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=6;
        live->ErrCode=6;
        return 0;
    }
    for (index=0;index<10u;++index) {
        if (OPEN_RECORD(index)->codec==STREAM_NONE) break;
    }
    if (index==10u) {
        OPEN_WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=6;
        live->ErrCode=6;
        return 0;
    }
    type=live->Type;
    if (type==STREAM_AUTO) type=native_audio_DetectType(live->Filename);
    /* Public SDK additionally names OGG/AAC. This firmware's actual dispatch
     * table accepts only the original eight types and is not extended here. */
    switch ((unsigned)type) {
#define OPEN_AUDIO_CODEC(name) \
    case STREAM_##name: \
        decoder=native_audio_codec_Open##name((native_audio_open_param *)live); \
        break;
    BBK_FOR_EACH_AUDIO_CODEC(OPEN_AUDIO_CODEC)
#undef OPEN_AUDIO_CODEC
    default: decoder=-1; break;
    }
    live->Type=type;
    live->ErrCode=(int)OPEN_WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR); /* fresh after factory */
    if (decoder==-1) return 0;

    if (OPEN_WORD(NATIVE_AUDIO_RAM_TASK_STATE_COUNT)==0u && native_audio_InitializeHardware()==-1) {
        /* As at 02087e2e, discharge the codec and ignore its return. */
        (void)OPEN_CLOSE(type)(decoder);
        native_audio_SetHardwareMode(0);
        OPEN_WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=9;
        live->Type=type;
        live->ErrCode=9; /* cached 9, not a fresh global load */
        return 0;
    }
    /* A fresh reload is required: hardware initialization may change globals. */
    OPEN_WORD(NATIVE_AUDIO_RAM_TASK_STATE_COUNT)=OPEN_WORD(NATIVE_AUDIO_RAM_TASK_STATE_COUNT)+1u;
    record=OPEN_RECORD(index);
    record->mode=type==STREAM_ADP?STREAM_RECORD:STREAM_PLAYBACK;
    if ((unsigned)live->Mode&STREAM_MEMORY) {
        record->mode=record->mode|STREAM_MEMORY;
        record->bit_rate=0;
    } else {
        (void)OPEN_STATUS(type)(decoder,&work.status.value);
        record->bit_rate=(long)work.status.value.info.dwBitRate;
    }
    /* 7ef4..7f4c: preserve volatile field write order and fresh parameters. */
    record->owns_scratch=0;
    record->playback.requested_rate=(unsigned)live->SamplingRate;
    record->lyric_changed=live->LyricProc;
    record->finished=live->FinishedProc;
    record->codec=type;
    record->decoder=(void *)(unsigned)decoder;
    record->state=STREAM_STOPPED;
    record->position=0;

    if ((record->mode&STREAM_PLAYBACK) && !((unsigned)live->Mode&(STREAM_NO_LYRIC|STREAM_MEMORY)) && type!=STREAM_MIX) {
        if (type==STREAM_BLM) {
            struct u_FAT_FILE *file=native_fs_fopen(live->Filename,container_read_mode);
            if (file) {
                unsigned status=(unsigned char)native_audio_ReadContainerMeta(file,work.header.value,&work.parser.value);
                if (!status) {
                    unsigned length=native_audio_ContainerTextLength(&work.parser.value);
                    if (length) {
                        unsigned text=native_runtime_malloc(length+1u);
                        if (text) {
                            unsigned copied=native_audio_ReadContainerText(&work.parser.value,file,(void *)text);
                            if (copied) {
                                *(volatile unsigned char *)(text+copied)=(unsigned char)status;
                                record->owns_scratch=native_audio_LoadLyrics(text,1);
                            }
                            native_runtime_free(text);
                        }
                    }
                }
                (void)native_fs_fclose(file);
            }
        } else {
            unsigned length=native_runtime_strlen((unsigned)live->Filename);
            unsigned path=native_runtime_malloc(length+1u);
            if (path) {
                (void)native_runtime_strcpy(path,(unsigned)live->Filename);
                /* Original assumes a normal extension; no extra length guard. */
                *(volatile unsigned char *)(path+length-3u)=0;
                (void)native_runtime_strcat(path,(unsigned)lyric_extension);
                record->owns_scratch=native_audio_LoadLyrics(path,0);
                native_runtime_free(path);
            }
        }
    }
    if (record->owns_scratch) {
        cursor=native_audio_GetLyricCursor(0);
        record->pending.tag=cursor;
        if (cursor) record->pending.due_ms=((const volatile native_audio_lyric_tag *)cursor)->Time;
        else record->pending.due_ms=AUDIO_NO_PENDING_TEXT;
    }
    if (((unsigned)live->Mode&STREAM_MEMORY) || type==STREAM_MIX) {
        record->playback.start_ms=0;
        record->position=0;
        record->playback.end_ms=0;
        record->playback.loops_remaining=0;
        record->state=STREAM_READY;
        value=record->playback.loops_remaining; /* reload after zero; worker may intervene */
        if ((int)value>0) record->playback.loops_remaining=value-1u;
        /* Open branches to the inactive case last. Preserve this ordering
         * for the register assignment at the end of its large stack frame. */
        unsigned active=OPEN_WORD(NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE);
        if(active!=0xffffffffu){
            AUDIO_STREAM_MEMBER(active,state)=STREAM_READY;
            (void)native_ros_set_flg(native_audio_worker_flag(active),1);
        }else (void)native_ros_set_flg(7,0x80u);
    }
    return (int)(index+1u);
}
