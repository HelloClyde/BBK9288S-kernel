/* SPDX-License-Identifier: Apache-2.0
 * Addresses identify the original worker's fixed RAM. These are not startup
 * templates. Worker, lyric parser, codec drivers and mixer own initialization.
 * Pointer-bearing words here store the 32-bit physical addresses used by all
 * existing readers. Keep arithmetic unsigned, including the active=-1 path.
 */
#ifndef NATIVE_AUDIO_RAM_H
#define NATIVE_AUDIO_RAM_H
typedef unsigned native_audio_address32;
typedef struct {
    unsigned active,error,waiters,elapsed,previous,offset,preroll,has_lyrics;
    unsigned ticks,waiting,eof,count,stalled,headphone,cleared_by_worker;
} native_audio_worker_state;
typedef struct {
    native_audio_address32 input,buffer;
    unsigned position,end_position;
    native_audio_address32 line,times,tags,text;
    unsigned bytes,count,current;
    native_audio_address32 artist,title,album,author;
    unsigned offset,memory;
    native_audio_address32 cursor,start;
} native_audio_lyric_state;
typedef struct {
    unsigned volume,enabled,rate,eq,channel,shutting_down,shutdown_count;
} native_audio_driver_state;
typedef struct { unsigned reg,value; } native_audio_register_entry;
typedef struct {
    unsigned head,tail;
    native_audio_register_entry slots[16];
} native_audio_register_queue;
typedef struct {unsigned milliseconds,bytes_read;} native_audio_progress;
/* The GetFavParam descriptor consists of a live timer word address
 * and two immutable font addresses. Only the timer is in RAM. */
typedef struct {
    volatile unsigned *milliseconds;
    const unsigned char *narrow_8x16;
    const unsigned char *gbk_glyphs;
} native_audio_fav;
typedef struct {
    unsigned short division;
    unsigned tempo;
    native_audio_address32 track,cursor;
    unsigned length;
} native_audio_mid_state;
typedef struct {
    unsigned handle;
    short open,running;
    unsigned buffer_size;
} native_audio_mixer_state;
typedef struct {
    native_audio_address32 next,source,first,end;
    int loop,flags;
} native_audio_mixer_node;

#define NATIVE_AUDIO_RAM_STREAMS_BASE 0x231962cu

#define NATIVE_AUDIO_RAM_TASK_STATE_BASE 0x23198acu
#define NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,active))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE==0x23198acu,"task_state.active");
#define NATIVE_AUDIO_RAM_TASK_STATE_ERROR (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,error))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_ERROR==0x23198b0u,"task_state.error");
#define NATIVE_AUDIO_RAM_TASK_STATE_WAITERS (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,waiters))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_WAITERS==0x23198b4u,"task_state.waiters");
#define NATIVE_AUDIO_RAM_TASK_STATE_ELAPSED (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,elapsed))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_ELAPSED==0x23198b8u,"task_state.elapsed");
#define NATIVE_AUDIO_RAM_TASK_STATE_PREVIOUS (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,previous))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_PREVIOUS==0x23198bcu,"task_state.previous");
#define NATIVE_AUDIO_RAM_TASK_STATE_OFFSET (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,offset))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_OFFSET==0x23198c0u,"task_state.offset");
#define NATIVE_AUDIO_RAM_TASK_STATE_PREROLL (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,preroll))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_PREROLL==0x23198c4u,"task_state.preroll");
#define NATIVE_AUDIO_RAM_TASK_STATE_HAS_LYRICS (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,has_lyrics))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_HAS_LYRICS==0x23198c8u,"task_state.has_lyrics");
#define NATIVE_AUDIO_RAM_TASK_STATE_TICKS (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,ticks))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_TICKS==0x23198ccu,"task_state.ticks");
#define NATIVE_AUDIO_RAM_TASK_STATE_WAITING (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,waiting))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_WAITING==0x23198d0u,"task_state.waiting");
#define NATIVE_AUDIO_RAM_TASK_STATE_EOF (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,eof))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_EOF==0x23198d4u,"task_state.eof");
#define NATIVE_AUDIO_RAM_TASK_STATE_COUNT (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,count))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_COUNT==0x23198d8u,"task_state.count");
#define NATIVE_AUDIO_RAM_TASK_STATE_STALLED (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,stalled))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_STALLED==0x23198dcu,"task_state.stalled");
#define NATIVE_AUDIO_RAM_TASK_STATE_HEADPHONE (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,headphone))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_HEADPHONE==0x23198e0u,"task_state.headphone");
#define NATIVE_AUDIO_RAM_TASK_STATE_CLEARED_BY_WORKER (NATIVE_AUDIO_RAM_TASK_STATE_BASE+(unsigned)__builtin_offsetof(native_audio_worker_state,cleared_by_worker))
_Static_assert(NATIVE_AUDIO_RAM_TASK_STATE_CLEARED_BY_WORKER==0x23198e4u,"task_state.cleared_by_worker");

#define NATIVE_AUDIO_RAM_FACTORIES_BASE 0x23198e8u

#define NATIVE_AUDIO_RAM_CLOSERS_BASE 0x2319908u

#define NATIVE_AUDIO_RAM_SEEKERS_BASE 0x2319928u

#define NATIVE_AUDIO_RAM_READERS_BASE 0x2319948u

#define NATIVE_AUDIO_RAM_BLOCKS_BASE 0x2319968u

#define NATIVE_AUDIO_RAM_OPERATION5_BASE 0x2319988u

#define NATIVE_AUDIO_RAM_WRITERS_BASE 0x23199a8u

#define NATIVE_AUDIO_RAM_STATUSES_BASE 0x23199c8u

#define NATIVE_AUDIO_RAM_LYRIC_BASE 0x23199e8u
#define NATIVE_AUDIO_RAM_LYRIC_INPUT (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,input))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_INPUT==0x23199e8u,"lyric.input");
#define NATIVE_AUDIO_RAM_LYRIC_BUFFER (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,buffer))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_BUFFER==0x23199ecu,"lyric.buffer");
#define NATIVE_AUDIO_RAM_LYRIC_POSITION (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,position))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_POSITION==0x23199f0u,"lyric.position");
#define NATIVE_AUDIO_RAM_LYRIC_END_POSITION (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,end_position))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_END_POSITION==0x23199f4u,"lyric.end_position");
#define NATIVE_AUDIO_RAM_LYRIC_LINE (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,line))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_LINE==0x23199f8u,"lyric.line");
#define NATIVE_AUDIO_RAM_LYRIC_TIMES (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,times))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_TIMES==0x23199fcu,"lyric.times");
#define NATIVE_AUDIO_RAM_LYRIC_TAGS (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,tags))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_TAGS==0x2319a00u,"lyric.tags");
#define NATIVE_AUDIO_RAM_LYRIC_TEXT (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,text))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_TEXT==0x2319a04u,"lyric.text");
#define NATIVE_AUDIO_RAM_LYRIC_BYTES (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,bytes))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_BYTES==0x2319a08u,"lyric.bytes");
#define NATIVE_AUDIO_RAM_LYRIC_COUNT (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,count))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_COUNT==0x2319a0cu,"lyric.count");
#define NATIVE_AUDIO_RAM_LYRIC_CURRENT (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,current))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_CURRENT==0x2319a10u,"lyric.current");
#define NATIVE_AUDIO_RAM_LYRIC_ARTIST (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,artist))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_ARTIST==0x2319a14u,"lyric.artist");
#define NATIVE_AUDIO_RAM_LYRIC_TITLE (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,title))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_TITLE==0x2319a18u,"lyric.title");
#define NATIVE_AUDIO_RAM_LYRIC_ALBUM (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,album))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_ALBUM==0x2319a1cu,"lyric.album");
#define NATIVE_AUDIO_RAM_LYRIC_AUTHOR (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,author))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_AUTHOR==0x2319a20u,"lyric.author");
#define NATIVE_AUDIO_RAM_LYRIC_OFFSET (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,offset))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_OFFSET==0x2319a24u,"lyric.offset");
#define NATIVE_AUDIO_RAM_LYRIC_MEMORY (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,memory))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_MEMORY==0x2319a28u,"lyric.memory");
#define NATIVE_AUDIO_RAM_LYRIC_CURSOR (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,cursor))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_CURSOR==0x2319a2cu,"lyric.cursor");
#define NATIVE_AUDIO_RAM_LYRIC_START (NATIVE_AUDIO_RAM_LYRIC_BASE+(unsigned)__builtin_offsetof(native_audio_lyric_state,start))
_Static_assert(NATIVE_AUDIO_RAM_LYRIC_START==0x2319a30u,"lyric.start");

#define NATIVE_AUDIO_RAM_DRIVER_BASE 0x2319a34u
#define NATIVE_AUDIO_RAM_DRIVER_VOLUME (NATIVE_AUDIO_RAM_DRIVER_BASE+(unsigned)__builtin_offsetof(native_audio_driver_state,volume))
_Static_assert(NATIVE_AUDIO_RAM_DRIVER_VOLUME==0x2319a34u,"driver.volume");
#define NATIVE_AUDIO_RAM_DRIVER_ENABLED (NATIVE_AUDIO_RAM_DRIVER_BASE+(unsigned)__builtin_offsetof(native_audio_driver_state,enabled))
_Static_assert(NATIVE_AUDIO_RAM_DRIVER_ENABLED==0x2319a38u,"driver.enabled");
#define NATIVE_AUDIO_RAM_DRIVER_RATE (NATIVE_AUDIO_RAM_DRIVER_BASE+(unsigned)__builtin_offsetof(native_audio_driver_state,rate))
_Static_assert(NATIVE_AUDIO_RAM_DRIVER_RATE==0x2319a3cu,"driver.rate");
#define NATIVE_AUDIO_RAM_DRIVER_EQ (NATIVE_AUDIO_RAM_DRIVER_BASE+(unsigned)__builtin_offsetof(native_audio_driver_state,eq))
_Static_assert(NATIVE_AUDIO_RAM_DRIVER_EQ==0x2319a40u,"driver.eq");
#define NATIVE_AUDIO_RAM_DRIVER_CHANNEL (NATIVE_AUDIO_RAM_DRIVER_BASE+(unsigned)__builtin_offsetof(native_audio_driver_state,channel))
_Static_assert(NATIVE_AUDIO_RAM_DRIVER_CHANNEL==0x2319a44u,"driver.channel");
#define NATIVE_AUDIO_RAM_DRIVER_SHUTTING_DOWN (NATIVE_AUDIO_RAM_DRIVER_BASE+(unsigned)__builtin_offsetof(native_audio_driver_state,shutting_down))
_Static_assert(NATIVE_AUDIO_RAM_DRIVER_SHUTTING_DOWN==0x2319a48u,"driver.shutting_down");
#define NATIVE_AUDIO_RAM_DRIVER_SHUTDOWN_COUNT (NATIVE_AUDIO_RAM_DRIVER_BASE+(unsigned)__builtin_offsetof(native_audio_driver_state,shutdown_count))
_Static_assert(NATIVE_AUDIO_RAM_DRIVER_SHUTDOWN_COUNT==0x2319a4cu,"driver.shutdown_count");

#define NATIVE_AUDIO_RAM_REGISTERS_BASE 0x2319a50u
#define NATIVE_AUDIO_RAM_REGISTERS_HEAD (NATIVE_AUDIO_RAM_REGISTERS_BASE+(unsigned)__builtin_offsetof(native_audio_register_queue,head))
_Static_assert(NATIVE_AUDIO_RAM_REGISTERS_HEAD==0x2319a50u,"registers.head");
#define NATIVE_AUDIO_RAM_REGISTERS_TAIL (NATIVE_AUDIO_RAM_REGISTERS_BASE+(unsigned)__builtin_offsetof(native_audio_register_queue,tail))
_Static_assert(NATIVE_AUDIO_RAM_REGISTERS_TAIL==0x2319a54u,"registers.tail");
#define NATIVE_AUDIO_RAM_REGISTERS_SLOTS (NATIVE_AUDIO_RAM_REGISTERS_BASE+(unsigned)__builtin_offsetof(native_audio_register_queue,slots))
_Static_assert(NATIVE_AUDIO_RAM_REGISTERS_SLOTS==0x2319a58u,"registers.slots");

#define NATIVE_AUDIO_RAM_MP3_CONTEXTS_BASE 0x2319ad8u

#define NATIVE_AUDIO_RAM_PROGRESS_BASE 0x2319b00u
#define NATIVE_AUDIO_RAM_PROGRESS_MILLISECONDS (NATIVE_AUDIO_RAM_PROGRESS_BASE+(unsigned)__builtin_offsetof(native_audio_progress,milliseconds))
_Static_assert(NATIVE_AUDIO_RAM_PROGRESS_MILLISECONDS==0x2319b00u,"progress.milliseconds");
#define NATIVE_AUDIO_RAM_PROGRESS_BYTES_READ (NATIVE_AUDIO_RAM_PROGRESS_BASE+(unsigned)__builtin_offsetof(native_audio_progress,bytes_read))
_Static_assert(NATIVE_AUDIO_RAM_PROGRESS_BYTES_READ==0x2319b04u,"progress.bytes_read");

#define NATIVE_AUDIO_RAM_FAVORITES_BASE 0x2319b08u
#define NATIVE_AUDIO_RAM_FAVORITES_MILLISECONDS (NATIVE_AUDIO_RAM_FAVORITES_BASE+(unsigned)__builtin_offsetof(native_audio_fav,milliseconds))
_Static_assert(NATIVE_AUDIO_RAM_FAVORITES_MILLISECONDS==0x2319b08u,"favorites.milliseconds");
#define NATIVE_AUDIO_RAM_FAVORITES_NARROW_8X16 (NATIVE_AUDIO_RAM_FAVORITES_BASE+(unsigned)__builtin_offsetof(native_audio_fav,narrow_8x16))
_Static_assert(NATIVE_AUDIO_RAM_FAVORITES_NARROW_8X16==0x2319b0cu,"favorites.narrow_8x16");
#define NATIVE_AUDIO_RAM_FAVORITES_GBK_GLYPHS (NATIVE_AUDIO_RAM_FAVORITES_BASE+(unsigned)__builtin_offsetof(native_audio_fav,gbk_glyphs))
_Static_assert(NATIVE_AUDIO_RAM_FAVORITES_GBK_GLYPHS==0x2319b10u,"favorites.gbk_glyphs");

#define NATIVE_AUDIO_RAM_PCM_CONTEXTS_BASE 0x2319b14u

#define NATIVE_AUDIO_RAM_ASF_CONTEXTS_BASE 0x2319b3cu

#define NATIVE_AUDIO_RAM_MID_CONTEXTS_BASE 0x2319b64u

#define NATIVE_AUDIO_RAM_MIDI_BASE 0x2319b8cu
#define NATIVE_AUDIO_RAM_MIDI_DIVISION (NATIVE_AUDIO_RAM_MIDI_BASE+(unsigned)__builtin_offsetof(native_audio_mid_state,division))
_Static_assert(NATIVE_AUDIO_RAM_MIDI_DIVISION==0x2319b8cu,"midi.division");
#define NATIVE_AUDIO_RAM_MIDI_TEMPO (NATIVE_AUDIO_RAM_MIDI_BASE+(unsigned)__builtin_offsetof(native_audio_mid_state,tempo))
_Static_assert(NATIVE_AUDIO_RAM_MIDI_TEMPO==0x2319b90u,"midi.tempo");
#define NATIVE_AUDIO_RAM_MIDI_TRACK (NATIVE_AUDIO_RAM_MIDI_BASE+(unsigned)__builtin_offsetof(native_audio_mid_state,track))
_Static_assert(NATIVE_AUDIO_RAM_MIDI_TRACK==0x2319b94u,"midi.track");
#define NATIVE_AUDIO_RAM_MIDI_CURSOR (NATIVE_AUDIO_RAM_MIDI_BASE+(unsigned)__builtin_offsetof(native_audio_mid_state,cursor))
_Static_assert(NATIVE_AUDIO_RAM_MIDI_CURSOR==0x2319b98u,"midi.cursor");
#define NATIVE_AUDIO_RAM_MIDI_LENGTH (NATIVE_AUDIO_RAM_MIDI_BASE+(unsigned)__builtin_offsetof(native_audio_mid_state,length))
_Static_assert(NATIVE_AUDIO_RAM_MIDI_LENGTH==0x2319b9cu,"midi.length");

#define NATIVE_AUDIO_RAM_WAV_CONTEXTS_BASE 0x2319ba0u

#define NATIVE_AUDIO_RAM_ADP_CONTEXTS_BASE 0x2319bc8u

#define NATIVE_AUDIO_RAM_BLM_CONTEXTS_BASE 0x2319bf0u

#define NATIVE_AUDIO_RAM_MIX_CONTEXTS_BASE 0x2319c1cu

#define NATIVE_AUDIO_RAM_MIXER_BASE 0x2319c44u
#define NATIVE_AUDIO_RAM_MIXER_HANDLE (NATIVE_AUDIO_RAM_MIXER_BASE+(unsigned)__builtin_offsetof(native_audio_mixer_state,handle))
_Static_assert(NATIVE_AUDIO_RAM_MIXER_HANDLE==0x2319c44u,"mixer.handle");
#define NATIVE_AUDIO_RAM_MIXER_OPEN (NATIVE_AUDIO_RAM_MIXER_BASE+(unsigned)__builtin_offsetof(native_audio_mixer_state,open))
_Static_assert(NATIVE_AUDIO_RAM_MIXER_OPEN==0x2319c48u,"mixer.open");
#define NATIVE_AUDIO_RAM_MIXER_RUNNING (NATIVE_AUDIO_RAM_MIXER_BASE+(unsigned)__builtin_offsetof(native_audio_mixer_state,running))
_Static_assert(NATIVE_AUDIO_RAM_MIXER_RUNNING==0x2319c4au,"mixer.running");
#define NATIVE_AUDIO_RAM_MIXER_BUFFER_SIZE (NATIVE_AUDIO_RAM_MIXER_BASE+(unsigned)__builtin_offsetof(native_audio_mixer_state,buffer_size))
_Static_assert(NATIVE_AUDIO_RAM_MIXER_BUFFER_SIZE==0x2319c4cu,"mixer.buffer_size");

/* Fixed-address aliases of the four C objects in audio_worker.c.
 * Keep these volatile: foreground changes and timer completion use
 * the same state, and ring indices are observed at each access. */
#define AUDIO_DRIVER_STATE (*(volatile native_audio_driver_state *)NATIVE_AUDIO_RAM_DRIVER_BASE)
#define AUDIO_REGISTER_FIFO (*(volatile native_audio_register_queue *)NATIVE_AUDIO_RAM_REGISTERS_BASE)
#define AUDIO_PROGRESS (*(volatile native_audio_progress *)NATIVE_AUDIO_RAM_PROGRESS_BASE)
#define AUDIO_FAVORITES (*(volatile native_audio_fav *)NATIVE_AUDIO_RAM_FAVORITES_BASE)
_Static_assert(sizeof(native_audio_driver_state)==28 && sizeof(native_audio_register_queue)==136 &&
               NATIVE_AUDIO_RAM_DRIVER_BASE+sizeof(native_audio_driver_state)==NATIVE_AUDIO_RAM_REGISTERS_BASE,
               "codec control and register queue");
_Static_assert(sizeof(native_audio_progress)==8 && sizeof(native_audio_fav)==12 &&
               NATIVE_AUDIO_RAM_PROGRESS_BASE+sizeof(native_audio_progress)==NATIVE_AUDIO_RAM_FAVORITES_BASE &&
               NATIVE_AUDIO_RAM_FAVORITES_BASE+sizeof(native_audio_fav)==NATIVE_AUDIO_RAM_PCM_CONTEXTS_BASE,
               "progress and GetFavParam descriptor");

#define NATIVE_AUDIO_RAM_CHANNELS_BASE 0x2319c50u

#define NATIVE_AUDIO_RAM_NODES_BASE 0x2319c54u

#define NATIVE_AUDIO_RAM_CACHE_BASE 0x2319dd4u

#define NATIVE_AUDIO_RAM_LISTS_BASE 0x2319dd8u

#endif
