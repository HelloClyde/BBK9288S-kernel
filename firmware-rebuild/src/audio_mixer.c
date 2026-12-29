/* SPDX-License-Identifier: Apache-2.0
 * Original mixer free-node cache and eight channel lists. A source descriptor
 * stays owned by its caller. Entries hold the start and end byte addresses.
 */
#include "native_audio_mixer_lists.h"
#include "native_audio_play.h"
#include "native_subsystems.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))

AUDIO_FN(native_audio_AllocMixerNode)
unsigned native_audio_AllocMixerNode(void)
{
    unsigned recent=AUDIO_MIX_CACHE;
    if (recent) {
        AUDIO_MIX_CACHE=0;
        return recent;
    }
    for (unsigned at=NATIVE_AUDIO_RAM_NODES_BASE;at<NATIVE_AUDIO_RAM_CACHE_BASE;at+=sizeof(mix_node))
        if (!NODE(at)->source) return at;
    return 0;
}

AUDIO_FN(native_audio_ReleaseMixerNode)
void native_audio_ReleaseMixerNode(unsigned node)
{
    AUDIO_MIX_CACHE=node;
    NODE(node)->source=0;
}

static inline __attribute__((always_inline))
void release_chain(unsigned head)
{
    while (head) {
        unsigned node=head;
        head=NODE(node)->next;
        native_audio_ReleaseMixerNode(node);
    }
}

/* On the first insert the slot is read again before every store. Subsequent
 * inserts and replacements keep a local address while the CPU is locked. */
static inline __attribute__((always_inline))
void setup_node(unsigned address,unsigned slot,volatile native_audio_mix_source *source,int loop,int flags)
{
    unsigned at=slot ? WORD(slot) : address;
    NODE(at)->source=(unsigned)source;
    at=slot ? WORD(slot) : address;
    NODE(at)->first=(unsigned)source->lpData;
    at=slot ? WORD(slot) : address;
    unsigned start=(unsigned)source->lpData;
    NODE(at)->end=start+(unsigned)source->dwLength;
    at=slot ? WORD(slot) : address;
    NODE(at)->loop=loop;
    at=slot ? WORD(slot) : address;
    NODE(at)->flags=flags;
    at=slot ? WORD(slot) : address;
    NODE(at)->next=0;
}

AUDIO_FN(native_audio_MSetChannel)
short native_audio_MSetChannel(int channel,native_audio_mix_source *source,int loop,int flags)
{
    /* Preserve the original signed upper bound and modular address math. */
    if (channel>=MIX_CHANNEL_CAPACITY || !AUDIO_MIX_STATE.open) return 0;
    (void)native_ros_loc_cpu();
    unsigned slot=NATIVE_AUDIO_RAM_LISTS_BASE+((unsigned)channel*sizeof(native_audio_address32));
    unsigned head=WORD(slot);
    if (!source) {
        if (head) {
            WORD(slot)=0;
            release_chain(head);
            --AUDIO_MIX_COUNT;
        }
    } else if (!head) {
        unsigned node=native_audio_AllocMixerNode();
        WORD(slot)=node;
        if (!node) goto exhausted;
        setup_node(0,slot,source,loop,flags);
        ++AUDIO_MIX_COUNT;
    } else if (flags&1) {
        WORD(slot)=0;
        release_chain(NODE(head)->next);
        setup_node(head,0,source,loop,flags);
        WORD(slot)=head;
    } else {
        unsigned node=native_audio_AllocMixerNode();
        if (!node) goto exhausted;
        setup_node(node,0,source,loop,flags);
        while (NODE(head)->next) head=NODE(head)->next;
        NODE(head)->next=node;
        ++AUDIO_MIX_COUNT;
    }
    (void)native_ros_unl_cpu();
    return 1;
exhausted:
    (void)native_ros_unl_cpu();
    return 0;
}
