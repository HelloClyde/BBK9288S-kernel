/* SPDX-License-Identifier: Apache-2.0 */
/* Complete original preview/newword history storage; private machine-slot ABI. */
#ifndef NATIVE_DICTIONARY_HISTORY_STORAGE_H
#define NATIVE_DICTIONARY_HISTORY_STORAGE_H
#include "native_runtime.h"
#include "fs_read_queries_abi.h"
#include "fs_path_abi.h"
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
/* Rows are packed byte representations: the first row starts at byte1,
 * not an aligned word boundary. The original moves them with memcpy. */
typedef struct native_dictionary_history_record {
    unsigned char count;
    unsigned char rows_bytes[100u*4u];
} native_dictionary_history_record;
typedef struct native_dictionary_history_cache {
    native_dictionary_history_record kind[10];
} native_dictionary_history_cache;
_Static_assert(sizeof(unsigned)==4 && sizeof(long)==4 && sizeof(void*)==4,"actual C33 ABI");
_Static_assert(sizeof(native_dictionary_history_record)==401 &&
 __builtin_offsetof(native_dictionary_history_record,rows_bytes)==1 &&
 _Alignof(native_dictionary_history_record)==1,"one count byte followed by100 raw words");
_Static_assert(sizeof(native_dictionary_history_cache)==4010,"ten401B records, original0xFAA allocation");
_Static_assert(sizeof(struct diskfree_t)==16 &&
 __builtin_offsetof(struct diskfree_t,avail_clusters)==4 &&
 __builtin_offsetof(struct diskfree_t,sectors_per_cluster)==8 &&
 __builtin_offsetof(struct diskfree_t,bytes_per_sector)==12,"actual GetFree producer16B");
/* R6.low8 kind, R7 raw-word destination, R8 unused, R9.low8 capacity.
 * Return is full R4,0..100; missing open does not touch output. */
unsigned native_dictionary_HistoryRead(unsigned,unsigned *,unsigned,unsigned);
int native_dictionary_HistoryOpen(void);
unsigned native_dictionary_HistoryClose(void);
unsigned native_dictionary_HistoryPush(unsigned,unsigned);
unsigned native_dictionary_ReadSavedRows(unsigned,unsigned *,unsigned,unsigned);
#endif
