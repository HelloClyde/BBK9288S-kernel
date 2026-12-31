/* SPDX-License-Identifier: Apache-2.0
 * Four complete original27-instruction count/cache/file lifecycles. */
#include "native_player_captions_rom.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_file_header_ram.h"
#include "native_dictionary_cache_ram.h"
#include "native_dictionary_count_methods.h"
#define COUNT_FN(n) __attribute__((used,noinline,section(".c_" #n)))

COUNT_FN(native_dictionary_CountBuiltin0)
void native_dictionary_CountBuiltin0(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned*)BBK_DICT_CACHE(0,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned*)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char*)BBK_DICT_TEXT_ROM(contemporary_file),(const char*)BBK_DICT_TEXT_ROM(contemporary_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned*)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}
COUNT_FN(native_dictionary_CountBuiltin1)
void native_dictionary_CountBuiltin1(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned*)BBK_DICT_CACHE(1,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned*)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char*)BBK_PLAYER_SHARED_TEXT(bilingual_file),(const char*)BBK_PLAYER_SHARED_TEXT(bilingual_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned*)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}
COUNT_FN(native_dictionary_CountBuiltin2)
void native_dictionary_CountBuiltin2(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned*)BBK_DICT_CACHE(2,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned*)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char*)BBK_DICT_TEXT_ROM(longman_file),(const char*)BBK_DICT_TEXT_ROM(longman_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned*)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}
COUNT_FN(native_dictionary_CountBuiltin3)
void native_dictionary_CountBuiltin3(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned*)BBK_DICT_CACHE(3,count);
    unsigned value=*cache;
    if(value){*(volatile unsigned*)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char*)BBK_DICT_TEXT_ROM(english_chinese_file),(const char*)BBK_DICT_TEXT_ROM(english_chinese_mode));
    if(!file)return;
    struct NativeDictionaryFileHeader header;
    (void)native_fs_abs_read(&header,BBK_DICT_HEADER_OFFSET,BBK_DICT_HEADER_BYTES,file);
    value=header.entry_count;
    *(volatile unsigned*)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}
