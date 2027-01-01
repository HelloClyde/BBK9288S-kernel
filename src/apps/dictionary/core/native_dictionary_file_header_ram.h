/* SPDX-License-Identifier: Apache-2.0
 * The first and second reads cover separate 128-byte ranges. Built-in
 * count providers read entry_count directly at file offset 128+12.
 * Fourteen source categories select 16 words in non-linear order.
 * The two unselected words are retained without assigned semantics.
 */
#ifndef NATIVE_DICTIONARY_FILE_HEADER_RAM_H
#define NATIVE_DICTIONARY_FILE_HEADER_RAM_H
struct NativeDictionaryFileHeader {
    unsigned prefix[3], entry_count, reserved16[3];
    unsigned section_offsets[16];
    unsigned tail[9];
};
struct NativeDictionaryHeaderPair {
    unsigned char first[128];
    struct NativeDictionaryFileHeader index;
};
extern volatile struct NativeDictionaryHeaderPair native_dictionary_headers;
#define BBK_DICT_HEADER_AT(m) (0x22e30ccu+__builtin_offsetof(struct NativeDictionaryHeaderPair,m))
#define BBK_DICT_HEADER_OFFSET __builtin_offsetof(struct NativeDictionaryHeaderPair,index)
#define BBK_DICT_HEADER_BYTES sizeof(struct NativeDictionaryFileHeader)
_Static_assert(BBK_DICT_HEADER_BYTES==128 && BBK_DICT_HEADER_OFFSET==128 && sizeof(native_dictionary_headers)==256,
               "two independent 128-byte reads");
_Static_assert(BBK_DICT_HEADER_AT(index)==0x22e314cu && BBK_DICT_HEADER_AT(index.entry_count)==0x22e3158u &&
               BBK_DICT_HEADER_AT(index.section_offsets[0])==0x22e3168u && BBK_DICT_HEADER_AT(index.section_offsets[15])==0x22e31a4u,
               "configuration header and section words");
#endif
