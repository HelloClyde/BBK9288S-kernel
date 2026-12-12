/* SPDX-License-Identifier: Apache-2.0
 * Six complete ordinary count suppliers and their actual private dispatcher.
 * Original data pointers are resource strings/cache fields, never old code.
 * Failure/short-read uninitialized output domains remain explicit and untested. */
#include "native_dictionary_count_remainder.h"
#define COUNT_FN(n) __attribute__((used,noinline,section(".c_" #n)))

/* The single typed Count10 definition lives in dictionary_count_table.c. */
COUNT_FN(native_dictionary_CountBuiltin4)
void native_dictionary_CountBuiltin4(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)0x238dec4u;
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)0x2206cccu,(const char *)0x2206ce8u);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin5)
void native_dictionary_CountBuiltin5(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)0x23818ecu;
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)0x21e8f68u,(const char *)0x21e8f84u);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin6)
void native_dictionary_CountBuiltin6(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)0x2388ee4u;
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)0x2206b98u,(const char *)0x2206bb4u);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin7)
void native_dictionary_CountBuiltin7(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)0x238ceccu;
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)0x2206cacu,(const char *)0x2206cc8u);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin8)
void native_dictionary_CountBuiltin8(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)0x2389edcu;
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)0x2206bb8u,(const char *)0x2206bd4u);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_CountBuiltin9)
void native_dictionary_CountBuiltin9(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned *)0x2391870u;
    unsigned value=*cache;
    if(value){*(volatile unsigned *)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char *)0x22340c0u,(const char *)0x22340d8u);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned *)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}

COUNT_FN(native_dictionary_SourceCount)
unsigned native_dictionary_SourceCount(unsigned raw_kind)
{
    unsigned kind=(unsigned char)raw_kind;
    if(kind>9)return *(volatile unsigned *)0x22f6c5cu;
    /* The factory does not initialize this local. Each successful supplier
     * must produce all4 bytes. fopen failure can leave it unwritten; short
     * reads may propagate indeterminate bytes. No zero/status is invented. */
    unsigned output;
    native_dictionary_count_methods[kind](&output);
    return output;
}
