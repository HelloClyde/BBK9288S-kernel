/* SPDX-License-Identifier: Apache-2.0
 * Each built-in dictionary owns a distinct cache. Provider numbers are
 * neither address order nor the desktop's reset order. The two records
 * can point into four 500-entry scratch tables. Only count and the lazy
 * initialization flag survive a desktop table reset.
 */
#ifndef NATIVE_DICTIONARY_CACHE_RAM_H
#define NATIVE_DICTIONARY_CACHE_RAM_H
#include "native_dictionary_configure.h"
struct SourceCache {
    native_dictionary_source_record pair[2];
    unsigned short table[2][2][500];
    unsigned count;
    unsigned char initialized, pad[3];
};
#define BBK_DICT_CACHE_0 0x2389ee4u
#define BBK_DICT_CACHE_1 0x238f888u
#define BBK_DICT_CACHE_2 0x238aee4u
#define BBK_DICT_CACHE_3 0x238deccu
#define BBK_DICT_CACHE_4 0x238ced4u
#define BBK_DICT_CACHE_5 0x23808fcu
#define BBK_DICT_CACHE_6 0x2387ef4u
#define BBK_DICT_CACHE_7 0x238bedcu
#define BBK_DICT_CACHE_8 0x2388eecu
#define BBK_DICT_CACHE_9 0x2390880u
#define BBK_DICT_CACHE(n,m) (BBK_DICT_CACHE_##n+__builtin_offsetof(struct SourceCache,m))
#define BBK_DICT_CACHE_BYTES(m) sizeof(((struct SourceCache *)0)->m)
#define BBK_DICT_SOURCE_WORD(p,m) ((p)+__builtin_offsetof(native_dictionary_source_record,m))
extern volatile struct SourceCache native_dictionary_cache_0, native_dictionary_cache_1,
    native_dictionary_cache_2, native_dictionary_cache_3, native_dictionary_cache_4,
    native_dictionary_cache_5, native_dictionary_cache_6, native_dictionary_cache_7,
    native_dictionary_cache_8, native_dictionary_cache_9;
_Static_assert(sizeof(struct SourceCache)==4088 && BBK_DICT_CACHE_BYTES(pair[0])==40 &&
               BBK_DICT_CACHE_BYTES(table[0][0])==1000 && __builtin_offsetof(struct SourceCache,table)==80 &&
               __builtin_offsetof(struct SourceCache,count)==0xff0 &&
               __builtin_offsetof(struct SourceCache,initialized)==0xff4,"dictionary source cache");
#endif
