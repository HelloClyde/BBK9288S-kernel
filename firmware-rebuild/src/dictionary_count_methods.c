/* SPDX-License-Identifier: Apache-2.0
 * Four complete original27-instruction count/cache/file lifecycles. */
#include "native_dictionary_count_methods.h"
#define COUNT_FN(n) __attribute__((used,noinline,section(".c_" #n)))

COUNT_FN(native_dictionary_CountBuiltin0)
void native_dictionary_CountBuiltin0(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned*)0x238aed4u;
    unsigned value=*cache;
    if(value){*(volatile unsigned*)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char*)0x2206bd8u,(const char*)0x2206bf4u);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned*)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}
COUNT_FN(native_dictionary_CountBuiltin1)
void native_dictionary_CountBuiltin1(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned*)0x2390878u;
    unsigned value=*cache;
    if(value){*(volatile unsigned*)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char*)0x22340a0u,(const char*)0x22340bcu);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned*)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}
COUNT_FN(native_dictionary_CountBuiltin2)
void native_dictionary_CountBuiltin2(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned*)0x238bed4u;
    unsigned value=*cache;
    if(value){*(volatile unsigned*)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char*)0x2206c8cu,(const char*)0x2206ca8u);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned*)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}
COUNT_FN(native_dictionary_CountBuiltin3)
void native_dictionary_CountBuiltin3(unsigned *output)
{
    volatile unsigned *cache=(volatile unsigned*)0x238eebcu;
    unsigned value=*cache;
    if(value){*(volatile unsigned*)output=value;return;}
    struct u_FAT_FILE *file=native_fs_fopen((const char*)0x2206cecu,(const char*)0x2206d04u);
    if(!file)return;
    unsigned header[32];
    (void)native_fs_abs_read(header,128,128,file);
    value=header[3];
    *(volatile unsigned*)output=value;
    *cache=value;
    (void)native_fs_fclose(file);
}
