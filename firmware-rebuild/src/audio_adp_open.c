/* SPDX-License-Identifier: Apache-2.0
 * Complete original 0208edb6..0208f006, 207 owned instructions.
 */
#include "native_audio_codec_contexts.h"
#include "native_audio_adp_context.h"
#include "native_audio_adp_open.h"
#define ADP_SLOTS native_audio_ram_adp_contexts
#define ADP_W(a) (*(volatile unsigned *)(a))
typedef struct {
    native_audio_adp_header header;
    struct diskfree_t free;
} native_audio_adp_work;
_Static_assert(sizeof(native_audio_adp_work)==76 && offsetof(native_audio_adp_work,free)==60,"original ADP work area before saved parameter pointer");
static const char adp_write_mode[]="wb"; /* fixed0224f36c, incl NUL */

__attribute__((used,noinline,section(".c_native_audio_codec_OpenADP")))
int native_audio_codec_OpenADP(native_audio_adp_open_param *parameters)
{
    native_audio_adp_work work;
    volatile native_audio_adp_open_param *live=parameters;
    unsigned index,context,value,allocated;
    if (((unsigned)live->Mode&8u) || (unsigned)live->SamplingRate-1000u>47000u) {
        ADP_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=5;return -1;
    }
    if(native_fs_get_free(0,&work.free)!=0) {
        ADP_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=1;return -1;
    }
    if(work.free.avail_clusters<=1u) {
        ADP_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=10;return -1;
    }
    struct u_FAT_FILE *file=native_fs_fopen(live->Filename,adp_write_mode);
    if(!file) {ADP_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=1;return -1;}
    (void)native_runtime_memset((unsigned)work.header.bytes,0,sizeof(work.header));
    native_adp_header_tags(&work.header.fields,ADP_RECORDING);
    work.header.fields.riff_bytes=0;
    work.header.fields.sample_rate=(unsigned)live->SamplingRate;
    work.header.fields.average_bytes=ADP_AVERAGE_BYTES;
    work.header.fields.sample_count=0;
    work.header.fields.data_bytes=0;
    if(native_fs_fwrite(work.header.bytes,1,sizeof(work.header),file)!=sizeof(work.header)) {
        /* Error store precedes the real close; no second error write. */
        ADP_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=1;(void)native_fs_fclose(file);return -1;
    }
    for(index=0;index<NATIVE_AUDIO_CONTEXT_COUNT;++index) if(!ADP_SLOTS[index]) break;
    if(index==NATIVE_AUDIO_CONTEXT_COUNT) {
        /* Original leaves this already-created/open file unclosed here. */
        ADP_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=6;return -1;
    }
    allocated=native_runtime_malloc(sizeof(native_audio_adp_context));
    ADP_SLOTS[index]=allocated;
    if(!allocated) {
        /* Same original open-file leak; no invented cleanup or free. */
        ADP_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=3;return -1;
    }
    /* Original zeros only the first76 bytes of a16460-byte allocation. */
    (void)native_runtime_memset(allocated,0,offsetof(native_audio_adp_context,payload));
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->file=file;
    context=ADP_SLOTS[index];value=(unsigned)live->SamplingRate;ADP_CONTEXT(context)->sample_rate=value;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->used=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.dwFileLength=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.dwDuration=0;
    context=ADP_SLOTS[index];value=(unsigned)live->SamplingRate;
    unsigned quotient=native_runtime_map_divide(value<<4,1000u);
    ADP_CONTEXT(context)->info.dwBitRate=quotient;
    context=ADP_SLOTS[index];value=(unsigned)live->SamplingRate;ADP_CONTEXT(context)->info.dwSampleRate=value;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.bSampleSize=ADP_SAMPLE_BITS;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.bChannels=ADP_CHANNELS;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.bIsVBR=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.bIsProtected=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.dwNumOfFrames=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.dwFrameSize=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.dwFrameDuration=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.dwFrameOffset=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.szArtist=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.szAlbumTitle=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.wYear=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.wTrackNumber=1;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.szGenre=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.szLyrics=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.szTitle=0;
    context=ADP_SLOTS[index];ADP_CONTEXT(context)->info.szComments=0;
    ADP_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=0;
    return(int)index;
}
