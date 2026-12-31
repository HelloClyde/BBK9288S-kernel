/* SPDX-License-Identifier: Apache-2.0 */
/* Five complete original ordinary bodies. No format repair, short-read fill,
 * count rollback, implicit ownership cleanup or new UI behavior is added. */
#include "native_dictionary_history_ram.h"
#include "native_dictionary_history_storage.h"
#define HISTORY_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define HW(a) (*(volatile unsigned *)(a))
#define HB(a) (*(volatile unsigned char *)(a))
/* Exact original GBK path bytes, recovered as ordinary string data. */
static const char history_path[]="A:\\\xcf\xb5\xcd\xb3\\\xc5\xe4\xd6\xc3\\preview.dat";
static const char saved_path[]="A:\\\xcf\xb5\xcd\xb3\\\xc5\xe4\xd6\xc3\\newword.dat";
static const char history_directory[]="a:\\\xcf\xb5\xcd\xb3\\\xc5\xe4\xd6\xc3";
static const char history_read_mode[]="rb",history_write_mode[]="wb";

static __attribute__((always_inline)) inline unsigned read_record(
    const char *path,unsigned kind,unsigned *output,unsigned capacity)
{
    unsigned char count=0;
    struct u_FAT_FILE *file=native_fs_fopen(path,history_read_mode);
    if(!file)return 0;
    (void)native_fs_fseek(file,(long)(kind*sizeof(native_dictionary_history_record)),0);
    (void)native_fs_fread(&count,1ul,1ul,file);
    (void)native_fs_fread(output,4ul,(unsigned long)capacity,file);
    (void)native_fs_fclose(file);
    return count>100u?100u:(unsigned)count;
}
HISTORY_FN(native_dictionary_HistoryRead)
unsigned native_dictionary_HistoryRead(unsigned raw_kind,unsigned *output,
                                       unsigned unused,unsigned raw_capacity)
{
    (void)unused;
    return read_record(history_path,(unsigned char)raw_kind,output,(unsigned char)raw_capacity);
}

HISTORY_FN(native_dictionary_HistoryOpen)
int native_dictionary_HistoryOpen(void)
{
    struct u_FAT_FILE *file=native_fs_fopen(history_path,history_read_mode);
    if(!file){
        struct diskfree_t free_space;
        /* Original ignores failure. No invented default free-space bytes. */
        (void)native_fs_get_free(0,&free_space);
        unsigned available=free_space.avail_clusters*free_space.sectors_per_cluster;
        available*=free_space.bytes_per_sector;
        if(available<=0x100du){HB(BBK_DICT_HISTORY(ready))=0;return 0;}
        unsigned cache=native_runtime_malloc(sizeof(native_dictionary_history_cache));
        HW(BBK_DICT_HISTORY(cache))=cache;
        if(!cache){native_runtime_free(cache);HB(BBK_DICT_HISTORY(ready))=0;return 0;}
        (void)native_runtime_memset(HW(BBK_DICT_HISTORY(cache)),0,sizeof(native_dictionary_history_cache));
        HB(BBK_DICT_HISTORY(ready))=1;return 1;
    }
    unsigned cache=native_runtime_malloc(sizeof(native_dictionary_history_cache));
    HW(BBK_DICT_HISTORY(cache))=cache;
    if(!cache){(void)native_fs_fclose(file);HB(BBK_DICT_HISTORY(ready))=0;return 0;}
    (void)native_fs_fread((void *)cache,1ul,(unsigned long)sizeof(native_dictionary_history_cache),file);
    (void)native_fs_fclose(file);
    HB(BBK_DICT_HISTORY(ready))=1;return 1;
}

HISTORY_FN(native_dictionary_HistoryClose)
unsigned native_dictionary_HistoryClose(void)
{
    if(HB(BBK_DICT_HISTORY(ready))==0)return 0;
    HB(BBK_DICT_HISTORY(ready))=0;
    if(native_fs_chdir(history_directory)==-1)(void)native_fs_mkdir(history_directory);
    struct u_FAT_FILE *file=native_fs_fopen(history_path,history_write_mode);
    if(file){
        (void)native_fs_fwrite((const void *)HW(BBK_DICT_HISTORY(cache)),1ul,(unsigned long)sizeof(native_dictionary_history_cache),file);
        (void)native_fs_fclose(file);
        native_runtime_free(HW(BBK_DICT_HISTORY(cache)));
        return 1;
    }
    native_runtime_free(HW(BBK_DICT_HISTORY(cache)));
    return 0;
}

HISTORY_FN(native_dictionary_HistoryPush)
unsigned native_dictionary_HistoryPush(unsigned raw_kind,unsigned row)
{
    unsigned row_value=row;
    unsigned kind=(unsigned char)raw_kind;
    unsigned base=HW(BBK_DICT_HISTORY(cache))+kind*sizeof(native_dictionary_history_record);
    volatile native_dictionary_history_record *record=(volatile native_dictionary_history_record *)base;
    unsigned count=record->count;
    if(count<=99u)record->count=(unsigned char)(record->count+1u);
    else count=99;
    unsigned rows=base+__builtin_offsetof(native_dictionary_history_record,rows_bytes);
    if(!count){
        (void)native_runtime_memcpy(rows,(unsigned)&row_value,4);
        return 1;
    }
    unsigned bytes=count*4u;
    unsigned temporary=native_runtime_malloc(bytes);
    if(!temporary)return 0; /* Count change intentionally remains. */
    (void)native_runtime_memcpy(temporary,rows,bytes);
    (void)native_runtime_memcpy(rows,(unsigned)&row_value,4);
    (void)native_runtime_memcpy(rows+4u,temporary,bytes);
    native_runtime_free(temporary);
    return 1;
}

HISTORY_FN(native_dictionary_ReadSavedRows)
unsigned native_dictionary_ReadSavedRows(unsigned raw_kind,unsigned *output,
                                         unsigned unused,unsigned raw_capacity)
{
    (void)unused;
    return read_record(saved_path,(unsigned char)raw_kind,output,(unsigned char)raw_capacity);
}

__attribute__((used,aligned(4),section(".bss.native_dictionary_history_handle")))
__typeof__(native_dictionary_history_handle) native_dictionary_history_handle;
_Static_assert(sizeof(native_dictionary_history_handle)==8,"native_dictionary_history_handle extent");
