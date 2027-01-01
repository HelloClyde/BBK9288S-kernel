/* SPDX-License-Identifier: Apache-2.0
 * The two handles have different lifetimes. Configuration owns table buffers
 * for its metadata file. Lookup and text reads share a separate source.
 * Publishing a source invalidates the index flag before any file access.
 * The original marks the index on a read attempt, even for a short read.
 */
#ifndef NATIVE_DICTIONARY_SOURCE_RAM_H
#define NATIVE_DICTIONARY_SOURCE_RAM_H
#include "native_dictionary_view_ram.h"
enum { BBK_DICT_TABLE_BYTES=1024 };
struct NativeDictionaryConfigurationRam {
    unsigned table_a, table_b;
    char name[BBK_DICT_PATH_BYTES];
    unsigned file;
};
struct NativeDictionarySourceRam {
    unsigned consumed;
    union {
        unsigned word;
        unsigned char low;
    } bits_left;
    unsigned char current_byte, reserved9;
    unsigned short written;
    unsigned file;
    unsigned char index_read, reserved17[3];
    char name[BBK_DICT_PATH_BYTES];
};
extern volatile struct NativeDictionaryConfigurationRam native_dictionary_configuration_ram;
extern volatile struct NativeDictionarySourceRam native_dictionary_source_ram;
#define DICT_CONFIG_RAM (*(volatile struct NativeDictionaryConfigurationRam *)0x2386944u)
#define DICT_SOURCE_RAM (*(volatile struct NativeDictionarySourceRam *)0x2386b58u)
_Static_assert(sizeof(native_dictionary_configuration_ram)==0x214,"configuration size");
_Static_assert(__builtin_offsetof(struct NativeDictionaryConfigurationRam,name)==8 &&
               __builtin_offsetof(struct NativeDictionaryConfigurationRam,file)==0x210,"config name and handle");
_Static_assert(sizeof(native_dictionary_source_ram)==0x21c,"source size");
_Static_assert(__builtin_offsetof(struct NativeDictionarySourceRam,bits_left.low)==4 &&
               __builtin_offsetof(struct NativeDictionarySourceRam,current_byte)==8 &&
               __builtin_offsetof(struct NativeDictionarySourceRam,written)==10,"text cursors");
_Static_assert(__builtin_offsetof(struct NativeDictionarySourceRam,file)==12 &&
               __builtin_offsetof(struct NativeDictionarySourceRam,index_read)==16 &&
               __builtin_offsetof(struct NativeDictionarySourceRam,name)==20,"stream, index flag and path");
#endif
