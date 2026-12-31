/* SPDX-License-Identifier: Apache-2.0 - verified media prefixes/public Audio ABI. */
#ifndef NATIVE_GUI_POWER_MEDIA_TYPES_H
#define NATIVE_GUI_POWER_MEDIA_TYPES_H
#include <stddef.h>
#include "native_audio_control.h"
struct native_gui_power_media_node_prefix;
typedef volatile struct native_gui_power_media_node_prefix *native_gui_power_media_node_addr;
typedef struct native_gui_power_media_node_prefix {
    unsigned eligible,payload_address;
    native_gui_power_media_node_addr link8,link12;
} native_gui_power_media_node_prefix;
typedef union native_gui_power_text_boundary414 {
    unsigned unclassified_word;
    struct {unsigned char observed_terminator_byte,unclassified_bytes[3];} bytes;
} native_gui_power_text_boundary414;
/* Only observed fields are named.414 is explicitly not silently added to the
 * payload capacity: factory count1024 writes that adjacent observed byte.
 * Unknown, untouched words retain their locations and are never initialized. */
typedef struct native_gui_power_media_context_prefix {
    native_gui_power_media_node_addr head,tail,current;
    unsigned audio_handle;
    unsigned reserved16;
    unsigned char lyric_text[1024];
    native_gui_power_text_boundary414 boundary414;
    unsigned text_length,node_count,stop_pending,reserved424,playback_mode;
    unsigned reserved42c[4];
    unsigned state,has_text,modal_key_seen,blm_file;
} native_gui_power_media_context_prefix;
_Static_assert(sizeof(native_gui_power_media_node_prefix)==16&&offsetof(native_gui_power_media_node_prefix,link8)==8&&offsetof(native_gui_power_media_node_prefix,link12)==12,"verified node prefix16");
_Static_assert(sizeof(native_gui_power_media_context_prefix)==0x44c&&offsetof(native_gui_power_media_context_prefix,lyric_text)==0x14&&offsetof(native_gui_power_media_context_prefix,boundary414)==0x414&&offsetof(native_gui_power_media_context_prefix,text_length)==0x418&&offsetof(native_gui_power_media_context_prefix,stop_pending)==0x420&&offsetof(native_gui_power_media_context_prefix,playback_mode)==0x428&&offsetof(native_gui_power_media_context_prefix,state)==0x43c&&offsetof(native_gui_power_media_context_prefix,has_text)==0x440&&offsetof(native_gui_power_media_context_prefix,modal_key_seen)==0x444&&offsetof(native_gui_power_media_context_prefix,blm_file)==0x448,"complete observed media prefix offsets");
_Static_assert(offsetof(native_gui_power_media_context_prefix,node_count)==0x41c,"actual media count word");
#include "native_audio_lyric.h"
typedef native_audio_lyric_tag native_gui_power_lyric_tag;
#endif
