/* SPDX-License-Identifier: Apache-2.0
 * Complete original 0208fe7c..0209000a, 135 owned instructions.
 */
#include "native_audio_codec_contexts.h"
#include "native_audio_wave_setup.h"
#include "native_audio_mix_open.h"
#define MIX_SLOTS native_audio_ram_mix_contexts
#define MIX_W(a) (*(volatile unsigned *)(a))
#define MIX_CTX ((volatile native_audio_mix_context *)context)

/* Ordinary WAV data from0224f374..0224f3a0, checked byte for byte. */
static const native_audio_wave_header mix_wave_header44=AUDIO_EMPTY_PCM_HEADER;
_Static_assert(sizeof(mix_wave_header44)==44,"original MIX WAV data44");

__attribute__((used,noinline,section(".c_native_audio_codec_OpenMIX")))
int native_audio_codec_OpenMIX(native_audio_mix_open_param *parameters)
{
    volatile native_audio_mix_open_param *live=parameters;
    unsigned index,context,allocated;
    /* Opposite of PCM: original MIX requires the memory bit to be clear. */
    if (((unsigned)live->Mode&8u) || (unsigned)live->SamplingRate-1000u>47000u) {
        MIX_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=5;
        return -1;
    }
    for(index=0;index<NATIVE_AUDIO_CONTEXT_COUNT;++index) if(!MIX_SLOTS[index]) break;
    if(index==NATIVE_AUDIO_CONTEXT_COUNT) {
        MIX_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=6;
        return -1;
    }
    allocated=native_runtime_malloc(sizeof(native_audio_mix_context));
    MIX_SLOTS[index]=allocated;
    if(!allocated) {
        MIX_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=3;
        return -1;
    }
    /* Unlike PCM, original MIX reloads its published slot for memset. */
    context=MIX_SLOTS[index];
    (void)native_runtime_memset(context,0,sizeof(native_audio_mix_context));
    context=MIX_SLOTS[index];
    (void)native_runtime_memcpy((unsigned)&MIX_CTX->header,(unsigned)&mix_wave_header44,sizeof(native_audio_wave_header));
    context=MIX_SLOTS[index];MIX_CTX->request=live->DataReqProc;
    if((unsigned)live->Mode&4u) {
        /* The original updates just the low byte of this little-endian field. */
        context=MIX_SLOTS[index];
        *(volatile unsigned char *)&MIX_CTX->header.channels=2;
    }
    native_audio_setup_wave(&MIX_SLOTS[index],live);
    MIX_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=0;
    return(int)index;
}
