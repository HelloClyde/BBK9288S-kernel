/* SPDX-License-Identifier: Apache-2.0
 * Shared by dictionary configuration, direct reads and buffered searches.
 * A block indexes sixteen entries. Its offset is stored on disk in 3 bytes,
 * expanded to a word before use. Keep the narrower count read on overflow.
 */
#ifndef NATIVE_DICTIONARY_READER_STATE_H
#define NATIVE_DICTIONARY_READER_STATE_H
typedef struct {
    unsigned index_start;
    unsigned field_04;      /* cleared at configuration, purpose not yet known */
    unsigned text_start;
    union {
        unsigned word;
        unsigned short low;
    } entry_count;
    unsigned file_end;
    unsigned block_number;
    unsigned short first_in_block;
    unsigned short last_delta;
    unsigned output_address;
    unsigned index_position;
    unsigned block_offset;
    unsigned read_position;
} NativeDictionaryReaderState;

_Static_assert(sizeof(NativeDictionaryReaderState)==44, "reader state size");
_Static_assert(__builtin_offsetof(NativeDictionaryReaderState,entry_count)==12, "entry count");
_Static_assert(__builtin_offsetof(NativeDictionaryReaderState,first_in_block)==24, "row in block");
_Static_assert(__builtin_offsetof(NativeDictionaryReaderState,last_delta)==26, "last row delta");
_Static_assert(__builtin_offsetof(NativeDictionaryReaderState,read_position)==40, "current read");
extern volatile NativeDictionaryReaderState native_dictionary_reader_state;
/* Layout is checked against native_dictionary_reader_state in each ELF.
 * Keep the fixed base visible to C33 so adjacent field loads may share
 * a base register and the existing instruction layout stays unchanged. */
#define DICT_READER (*(volatile NativeDictionaryReaderState *)0x22e4430u)
#endif
