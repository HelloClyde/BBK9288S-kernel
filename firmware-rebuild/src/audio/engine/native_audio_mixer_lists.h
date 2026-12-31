/* SPDX-License-Identifier: Apache-2.0
 * Source descriptors stay owned by the caller. The node holds a mutable
 * first unread sample address and resets it from source->lpData on replay. */
#ifndef NATIVE_AUDIO_MIXER_LISTS_H
#define NATIVE_AUDIO_MIXER_LISTS_H
#include "native_audio_ram.h"
#include "native_audio_stream.h"
enum { MIX_CHANNEL_CAPACITY=8, MIX_NODE_CAPACITY=16 };
typedef native_audio_address32 native_mix_heads[MIX_CHANNEL_CAPACITY];
typedef native_audio_mixer_node native_mix_pool[MIX_NODE_CAPACITY];
typedef native_audio_mixer_node mix_node;
#define NODE(a) ((volatile mix_node *)(unsigned)(a))
/* Shared with mixer startup, channel edits, and the sample callback.
 * Read each volatile field in place. No snapshot is shared across a
 * release, and the first insertion still refetches the channel head. */
#define AUDIO_MIX_STATE (*(volatile native_audio_mixer_state *)NATIVE_AUDIO_RAM_MIXER_BASE)
#define AUDIO_MIX_COUNT (*(volatile unsigned char *)NATIVE_AUDIO_RAM_CHANNELS_BASE)
#define AUDIO_MIX_CACHE (*(volatile native_audio_address32 *)NATIVE_AUDIO_RAM_CACHE_BASE)
_Static_assert(sizeof(native_audio_mixer_state)==12 &&
               NATIVE_AUDIO_RAM_MIXER_BASE+sizeof(native_audio_mixer_state)==NATIVE_AUDIO_RAM_CHANNELS_BASE,
               "mixer controls end at channel count");

/* The word address for the sample cursor must follow the current
 * channel head. Recompute it when a completed node has been released. */
static inline __attribute__((always_inline))
volatile native_audio_address32 *native_audio_mix_cursor(unsigned node)
{
    return (volatile native_audio_address32 *)(node + offsetof(mix_node,first));
}

static inline __attribute__((always_inline))
unsigned native_audio_mix_restart(unsigned source)
{
    return (unsigned)((volatile native_audio_mix_source *)source)->lpData;
}
_Static_assert(sizeof(native_mix_heads)==32 && sizeof(native_mix_pool)==384 &&
               NATIVE_AUDIO_RAM_NODES_BASE+sizeof(native_mix_pool)==NATIVE_AUDIO_RAM_CACHE_BASE &&
               NATIVE_AUDIO_RAM_CACHE_BASE+sizeof(native_audio_address32)==NATIVE_AUDIO_RAM_LISTS_BASE,
               "mixer node pool, released node and channel lists");
_Static_assert(sizeof(mix_node)==24 && offsetof(mix_node,next)==0 &&
               offsetof(mix_node,source)==4 && offsetof(mix_node,first)==8 &&
               offsetof(mix_node,end)==12 && offsetof(mix_node,loop)==16 &&
               offsetof(mix_node,flags)==20,"mixer node");
_Static_assert(offsetof(native_audio_mix_source,lpData)==0 &&
               offsetof(native_audio_mix_source,dwLength)==4,"caller data descriptor");
#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
_Static_assert(MAX_MIXER_CHANNEL==MIX_CHANNEL_CAPACITY,"SDK channel limit");
#endif
#endif

