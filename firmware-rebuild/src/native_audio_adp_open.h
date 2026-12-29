/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_ADP_OPEN_H
#define NATIVE_AUDIO_ADP_OPEN_H
#include "native_audio_control.h"
#include "native_runtime.h"
#include "native_runtime_integer.h"
#include "native_audio_open_param.h"
typedef native_audio_open_param native_audio_adp_open_param;
/* Exact selected fs_volume_queries.c private provider layout/prototype.
 * Supplied genuine Down_Include has no public FS header for this type. */
struct diskfree_t {unsigned total_clusters,avail_clusters,sectors_per_cluster,bytes_per_sector;};
_Static_assert(sizeof(struct diskfree_t)==16 && offsetof(struct diskfree_t,avail_clusters)==4,"private diskfree16 fields");
int native_audio_codec_OpenADP(native_audio_adp_open_param *);
#include "native_runtime_bytes.h"
_Static_assert(sizeof(native_audio_adp_open_param)==32 && offsetof(native_audio_adp_open_param,Mode)==4 && offsetof(native_audio_adp_open_param,Filename)==8 && offsetof(native_audio_adp_open_param,SamplingRate)==12,"actual ADP parameter offsets");
_Static_assert(sizeof(int)==4 && sizeof(long)==4 && sizeof(void*)==4,"C33 word ABI");
#endif
