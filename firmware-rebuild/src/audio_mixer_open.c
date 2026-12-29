/* SPDX-License-Identifier: Apache-2.0
 * Original mixer startup and callbacks. The channel lists, 16-node
 * pool and one-entry cache are shared with audio_mixer.c.
 */
#include "native_audio_dispatch_ids.h"
#include "native_audio_mixer_lists.h"
#include "native_audio_mixer_open.h"
#include "native_audio_open.h"
#include "native_audio_play.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(a))
#define HALF(a) (*(volatile short *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define FIRST_CHANNEL NATIVE_AUDIO_RAM_LISTS_BASE

AUDIO_FN(native_audio_MixerZero)
unsigned native_audio_MixerZero(unsigned destination,unsigned length)
{
    while (destination&3u) {
        BYTE(destination++)=0;
        length--;
    }
    while ((int)length>4) {
        WORD(destination)=0;
        destination+=4;
        length-=4;
    }
    while (length) {
        BYTE(destination++)=0;
        length--;
    }
    return 0;
}

AUDIO_FN(native_audio_MixerData)
long native_audio_MixerData(void *buffer,long length)
{
    if (!AUDIO_MIX_STATE.running || !AUDIO_MIX_COUNT) {
        (void)native_audio_MixerZero((unsigned)buffer,(unsigned)length);
        return length;
    }
    unsigned samples=(unsigned)(length/2);
    unsigned out=(unsigned)buffer;
    for (unsigned i=0;i<samples;i++) {
        int sum=0,active=0;
        for (unsigned slot=FIRST_CHANNEL;slot<FIRST_CHANNEL+sizeof(native_mix_heads);slot+=sizeof(native_audio_address32)) {
            unsigned node=WORD(slot);
            if (!node) continue;
            unsigned cursor=*native_audio_mix_cursor(node);
            if (cursor>=NODE(node)->end) {
                int loops=NODE(node)->loop;
                if (loops>0) NODE(node)->loop=loops-1;
                if (loops==1) {
                    WORD(slot)=NODE(node)->next;
                    native_audio_ReleaseMixerNode(node);
                    node=WORD(slot);
                    if (!node) {
                        AUDIO_MIX_COUNT--;
                        continue;
                    }
                } else *native_audio_mix_cursor(node)=native_audio_mix_restart(NODE(node)->source);
            }
            cursor=*native_audio_mix_cursor(node);
            sum+=HALF(cursor);
            *native_audio_mix_cursor(node)=cursor+2;
            active++;
            if ((signed char)AUDIO_MIX_COUNT==active) break;
        }
        if (sum>32767) sum=32767;
        if (sum< -32768) sum=-32768;
        HALF(out)=(short)sum;
        out+=2;
    }
    return (long)(samples<<1);
}

AUDIO_FN(native_audio_MixerFinished)
int native_audio_MixerFinished(int handle,int error)
{
    (void)handle;
    (void)error;
    return native_audio_MClose();
}

AUDIO_FN(native_audio_MOpen)
short native_audio_MOpen(native_audio_mixer_open_param *parameters)
{
    volatile native_audio_mixer_open_param *live=parameters;
    native_audio_open_param open;
    if (AUDIO_MIX_STATE.open) return 0;
    AUDIO_MIX_STATE.buffer_size=(unsigned)live->dwBufferSize;
    AUDIO_MIX_COUNT=0;
    /* MIX does not consume Filename. ErrCode belongs to AudioOpen. */
    open.Type=STREAM_MIX;
    open.Mode=STREAM_PLAYBACK;
    open.SamplingRate=live->dwSampleRate;
    open.LyricProc=0;
    open.FinishedProc=native_audio_MixerFinished;
    open.DataReqProc=native_audio_MixerData;
    AUDIO_MIX_CACHE=0;
    int handle=native_audio_Open(&open);
    AUDIO_MIX_STATE.handle=(unsigned)handle;
    if (!handle) return 0;
    (void)native_audio_MixerZero(FIRST_CHANNEL,sizeof(native_mix_heads));
    (void)native_audio_MixerZero(NATIVE_AUDIO_RAM_NODES_BASE,sizeof(native_mix_pool));
    AUDIO_MIX_STATE.open=1;
    return 1;
}
