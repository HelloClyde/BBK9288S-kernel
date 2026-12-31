/* SPDX-License-Identifier: Apache-2.0
 * Direct and cached readers share one decoder. The file reader may supply
 * 0x5000 bytes while cached reads supply at most 0x1000 bytes. Never clear
 * the rest on a short read. Old searches observe these globals by address.
 */
#ifndef NATIVE_DICTIONARY_DECODER_RAM_H
#define NATIVE_DICTIONARY_DECODER_RAM_H
enum {
    BBK_DICT_HISTORY_SIZE=0x56f, BBK_DICT_PACKED_INDEX_SIZE=0x8dc,
    BBK_DICT_INPUT_SIZE=0x5000
};
struct NativeDictionaryRange {
    unsigned history_size;
    unsigned short row, reserved6;
    unsigned first, limit;
    unsigned field_10; /* Set to all ones on buffered configuration. */
};
union NativeDictionarySymbol {
    unsigned short code;
    unsigned char low;
};
struct NativeDictionaryInput {
    unsigned short next_byte, reserved2;
    unsigned index_offset;
};
struct NativeDictionaryLookup {
    unsigned short node, reserved2;
    unsigned cached_data;
    unsigned char position, reserved9[3];
    unsigned current;
    unsigned short order, reserved18;
    unsigned char word[100];
    unsigned short length;
    unsigned char found, reserved123;
    unsigned middle, match, span;
    unsigned char latin, actual, wanted, reserved139;
    unsigned field_8c, field_90;
};
struct NativeDictionaryBranches {
    unsigned zero, one;
};
extern volatile struct NativeDictionaryRange native_dictionary_range_ram;
extern volatile unsigned char native_dictionary_history[BBK_DICT_HISTORY_SIZE];
extern volatile union NativeDictionarySymbol native_dictionary_symbol_ram;
extern volatile struct NativeDictionaryInput native_dictionary_input_ram;
extern volatile unsigned char native_dictionary_packed_index[BBK_DICT_PACKED_INDEX_SIZE];
extern volatile struct NativeDictionaryLookup native_dictionary_lookup_ram;
extern volatile struct NativeDictionaryBranches native_dictionary_branches_ram;
extern volatile unsigned char native_dictionary_text_block[BBK_DICT_INPUT_SIZE];
extern volatile unsigned native_dictionary_query_address;

_Static_assert(__builtin_offsetof(struct NativeDictionaryRange,first)==8, "first row");
_Static_assert(__builtin_offsetof(struct NativeDictionaryInput,index_offset)==4, "index offset");
_Static_assert(__builtin_offsetof(struct NativeDictionaryLookup,word)==20, "word buffer");
_Static_assert(__builtin_offsetof(struct NativeDictionaryLookup,length)==120, "word length");
_Static_assert(__builtin_offsetof(struct NativeDictionaryLookup,middle)==124, "search midpoint");
_Static_assert(__builtin_offsetof(struct NativeDictionaryLookup,latin)==136, "comparison mode");
_Static_assert(__builtin_offsetof(struct NativeDictionaryLookup,field_90)==144, "last reset word");

/* Fixed addresses allow C33 to fold neighbouring accesses. Keep the original
 * modulo-32-bit addressing for signed byte cursors, including wraparound. */
#define DICT_RANGE (*(volatile struct NativeDictionaryRange *)0x22e31d0u)
#define DICT_HISTORY_BASE 0x22e31ecu
#define DICT_SYMBOL (*(volatile union NativeDictionarySymbol *)0x22e37c8u)
#define DICT_INPUT (*(volatile struct NativeDictionaryInput *)0x22e37d0u)
#define DICT_INDEX_BASE 0x22e37d8u
#define DICT_LOOKUP (*(volatile struct NativeDictionaryLookup *)0x22e4390u)
#define DICT_WORD_BASE ((unsigned)DICT_LOOKUP.word)
#define DICT_BRANCHES (*(volatile struct NativeDictionaryBranches *)0x22e4428u)
#define DICT_TEXT_BASE 0x22e445cu
#define DICT_QUERY_ADDRESS (*(volatile unsigned *)0x22e945cu)
#endif
