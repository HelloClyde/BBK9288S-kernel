/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_CODEC_CLOSE_STATUS_H
#define NATIVE_CODEC_CLOSE_STATUS_H
#include "native_runtime.h"

/* Private codec handles are signed integer indices, not object pointers.
 * Each original checks only handle > 9. Negative inputs are outside the
 * currently validated allocated-table domain; do not silently add a guard.
 * These results are full R4 words (0/1), not the public AudioClose short. */
typedef int (*native_codec_index_close_proc)(int);
typedef int (*native_codec_index_status_proc)(int,void *);
int native_codec_CloseMP3(int);
int native_codec_CloseASF(int);
int native_codec_CloseMID(int);
int native_codec_CloseWAV(int);
int native_codec_ClosePCM(int);
int native_codec_CloseADP(int);
int native_codec_CloseBLM(int);
int native_codec_CloseMIX(int);
int native_codec_StatusMP3(int,void *);
int native_codec_StatusASF(int,void *);
int native_codec_StatusMID(int,void *);
int native_codec_StatusWAV(int,void *);
int native_codec_StatusPCM(int,void *);
int native_codec_StatusADP(int,void *);
int native_codec_StatusBLM(int,void *);
int native_codec_StatusMIX(int,void *);
_Static_assert(sizeof(int)==4 && sizeof(unsigned)==4 && sizeof(long)==4 && sizeof(void*)==4,"C33 word ABI");
_Static_assert(sizeof(native_codec_index_close_proc)==4 && sizeof(native_codec_index_status_proc)==4,"flat function pointers");
#endif
