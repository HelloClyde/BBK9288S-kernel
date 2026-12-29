/* SPDX-License-Identifier: Apache-2.0
 * Six complete ordinary count suppliers and their actual private dispatcher.
 * Original data pointers are resource strings/cache fields, never old code.
 * Failure/short-read uninitialized output domains remain explicit and untested. */
#include "native_player_captions_rom.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_file_header_ram.h"
#include "native_dictionary_cache_ram.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_count_remainder.h"
#define COUNT_FN(n) __attribute__((used,noinline,section(".c_" #n)))

/* The single typed Count10 definition lives in dictionary_count_table.c. */
COUNT_FN(native_dictionary_CountBuiltin4)
void native_dictionary_CountBuiltin4(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)BBK_DICT_CACHE(4,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)BBK_DICT_TEXT_ROM(modern_chinese_file),(const char *)BBK_DICT_TEXT_ROM(modern_chinese_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin5)
void native_dictionary_CountBuiltin5(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)BBK_DICT_CACHE(5,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)BBK_DICT_FILES_ROM(idiom_file),(const char *)BBK_DICT_FILES_ROM(binary_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin6)
void native_dictionary_CountBuiltin6(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)BBK_DICT_CACHE(6,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)BBK_DICT_TEXT_ROM(phrase_file),(const char *)BBK_DICT_TEXT_ROM(phrase_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin7)
void native_dictionary_CountBuiltin7(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)BBK_DICT_CACHE(7,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)BBK_DICT_TEXT_ROM(new_words_file),(const char *)BBK_DICT_TEXT_ROM(new_words_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin8)
void native_dictionary_CountBuiltin8(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)BBK_DICT_CACHE(8,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)BBK_DICT_TEXT_ROM(chinese_english_file),(const char *)BBK_DICT_TEXT_ROM(chinese_english_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin9)
void native_dictionary_CountBuiltin9(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)BBK_DICT_CACHE(9,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)BBK_PLAYER_SHARED_TEXT(classic_file),(const char *)BBK_PLAYER_SHARED_TEXT(classic_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_SourceCount)
unsigned native_dictionary_SourceCount(unsigned raw_kind)
{
    unsigned kind=(unsigned char)raw_kind;
    if(kind>9)return *(volatile unsigned *)BBK_DICT_EXTERNAL(records[0].word24);
    /* The factory does not initialize this local. Each successful supplier
     * must produce all4 bytes. fopen failure can leave it unwritten; short
     * reads may propagate indeterminate bytes. No zero/status is invented. */
    unsigned output;
    native_dictionary_count_methods[kind](&output);
    return output;
}
