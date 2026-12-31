/* SPDX-License-Identifier: Apache-2.0
 * Complete original 0208c86a..0208c9c6, 117 owned instructions.
 */
#include "native_audio_codec_contexts.h"
#include "native_audio_wave_setup.h"
#include "native_audio_pcm_open.h"
#define PCM_SLOTS native_audio_ram_pcm_contexts
#define PCM_W(a) (*(volatile unsigned *)(a))
#define PCM_CTX ((volatile native_audio_pcm_context *)context)

/* Fixed 0224ef2c..0224ef58 is ordinary WAV header data, never executed.
 * All eleven words are locked against the original input by the audit.
 * The selected native DMA copy consumes exactly44 source bytes. */
static const native_audio_wave_header pcm_wave_header44=AUDIO_EMPTY_PCM_HEADER;
_Static_assert(sizeof(pcm_wave_header44)==44,"original WAV data44");

__attribute__((used,noinline,section(".c_native_audio_codec_OpenPCM")))
int native_audio_codec_OpenPCM(native_audio_pcm_open_param *parameters)
{
    volatile native_audio_pcm_open_param *live=parameters;
    unsigned index,context,allocated;
    if (!((unsigned)live->Mode&8u)) {
        PCM_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=5;
        return -1;
    }
    /* Original unsigned subtract/range check: 1000..48000 inclusive. */
    if ((unsigned)live->SamplingRate-1000u>47000u) {
        PCM_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=5;
        return -1;
    }
    for(index=0;index<NATIVE_AUDIO_CONTEXT_COUNT;++index) if(!PCM_SLOTS[index]) break;
    if(index==NATIVE_AUDIO_CONTEXT_COUNT) {
        PCM_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=6;
        return -1;
    }
    allocated=native_runtime_malloc(sizeof(native_audio_pcm_context));
    PCM_SLOTS[index]=allocated; /* publish even the zero allocation result */
    if(!allocated) {
        PCM_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=3;
        return -1;
    }
    (void)native_runtime_memset(allocated,0,sizeof(native_audio_pcm_context));
    context=PCM_SLOTS[index];
    (void)native_fs_dma_copy((unsigned)&PCM_CTX->header,(unsigned)&pcm_wave_header44,sizeof(native_audio_wave_header));

    native_audio_setup_wave(&PCM_SLOTS[index],live);
    PCM_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=0;
    return(int)index;
}
