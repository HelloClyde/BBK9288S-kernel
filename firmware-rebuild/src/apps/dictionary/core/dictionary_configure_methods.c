/* Complete Configure10 ordinary logic. Shared source is expanded by normal C
 * inlining into every provider, with each original's independently proved data
 * locations and the tenth provider's distinct reset timing retained. */
#include "native_player_captions_rom.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_cache_ram.h"
#include "native_dictionary_search_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_configure.h"
#define DCMETHOD_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define MW(a) (*(volatile unsigned *)(a))
#define MB(a) (*(volatile unsigned char *)(a))
typedef struct {
    unsigned record_a,path,init_flag,buffer_a0,buffer_a1,buffer_b0,buffer_b1;
    unsigned reset_before_all_subsources;
} configure_locations;

static __attribute__((always_inline)) inline void copy_record_tables(unsigned record,unsigned first,unsigned second)
{
    volatile native_dictionary_source_record *r=(volatile native_dictionary_source_record *)record;
    /* LD.H counts are signed16, then SLL32 by1. Negative lengths are not
     * repaired or silently reinterpreted as positive unsigned16 lengths. */
    unsigned bytes=(unsigned)(int)(short)r->count_a_raw<<1;
    unsigned input=r->table_a;
    (void)native_runtime_memcpy(first,input,bytes);
    bytes=(unsigned)(int)(short)r->count_b_raw<<1;
    input=r->table_b;
    (void)native_runtime_memcpy(second,input,bytes);
    r->table_a=first;
    r->table_b=second;
}

static __attribute__((always_inline)) inline void configure_builtin(unsigned raw_subsource,unsigned char *status,configure_locations p)
{
    unsigned subsource=(unsigned char)raw_subsource;
    native_dictionary_source_record local; /* Original uncached40B is uninitialized. */
    unsigned result;
    if(MB(BBK_DICT_ROWS_ADDR(buffered))){
        if(!MB(p.init_flag)){
            MW(BBK_DICT_SOURCE_WORD(p.record_a,word36))=0;
            MB(p.init_flag)=1;
        }
        unsigned capacity=MW(BBK_DICT_SOURCE_WORD(p.record_a,word36));
        if(capacity){
            result=(short)native_dictionary_ActivateBufferedSource((const native_dictionary_source_record *)p.record_a,capacity)!=0;
        }else{
            if(!(unsigned char)native_dictionary_LoadConfiguration((const char *)p.path,(native_dictionary_source_record *)p.record_a,subsource)){
                *(volatile unsigned char *)status=0;return;
            }
            copy_record_tables(p.record_a,p.buffer_a0,p.buffer_a1);
            capacity=MW(BBK_DICT_SOURCE_WORD(p.record_a,word36));
            result=(short)native_dictionary_ActivateBufferedSource((const native_dictionary_source_record *)p.record_a,capacity)!=0;
        }
    }else{
        /* Provider9 does this before the subsource branch. Other9 do it only
         * for subsource0. This is an original difference, not a shared default. */
        if(p.reset_before_all_subsources||subsource==0){
            if(MB(BBK_DICT_SEARCH_OPTIONS(searching)))MW(BBK_DICT_SOURCE_WORD(p.record_a,word24))=0;
        }
        if(subsource==0){
            if(MW(BBK_DICT_SOURCE_WORD(p.record_a,word24))){
                result=(short)native_dictionary_ActivateSource((const native_dictionary_source_record *)p.record_a)!=0;
            }else{
                if(!(unsigned char)native_dictionary_LoadConfiguration((const char *)p.path,(native_dictionary_source_record *)p.record_a,subsource)){
                    *(volatile unsigned char *)status=0;return;
                }
                copy_record_tables(p.record_a,p.buffer_a0,p.buffer_a1);
                result=(short)native_dictionary_ActivateSource((const native_dictionary_source_record *)p.record_a)!=0;
            }
        }else if(subsource==1){
            unsigned record_b=p.record_a+sizeof(native_dictionary_source_record);
            if(MW(BBK_DICT_SOURCE_WORD(record_b,word24))){
                result=(short)native_dictionary_ActivateSource((const native_dictionary_source_record *)record_b)!=0;
            }else{
                if(!(unsigned char)native_dictionary_LoadConfiguration((const char *)p.path,(native_dictionary_source_record *)record_b,subsource)){
                    *(volatile unsigned char *)status=0;return;
                }
                copy_record_tables(record_b,p.buffer_b0,p.buffer_b1);
                result=(short)native_dictionary_ActivateSource((const native_dictionary_source_record *)record_b)!=0;
            }
        }else{
            if(!(unsigned char)native_dictionary_LoadConfiguration((const char *)p.path,&local,subsource)){
                *(volatile unsigned char *)status=0;return;
            }
            result=(short)native_dictionary_ActivateSource(&local)!=0;
        }
    }
    *(volatile unsigned char *)status=(unsigned char)result;
}

#define DEFINE_CONFIGURE(n,path,reset) \
DCMETHOD_FN(native_dictionary_ConfigureBuiltin##n) \
void native_dictionary_ConfigureBuiltin##n(unsigned raw_subsource,unsigned char *status) \
{configure_builtin(raw_subsource,status,(configure_locations){ \
    BBK_DICT_CACHE(n,pair[0]),path,BBK_DICT_CACHE(n,initialized), \
    BBK_DICT_CACHE(n,table[0][0]),BBK_DICT_CACHE(n,table[0][1]), \
    BBK_DICT_CACHE(n,table[1][0]),BBK_DICT_CACHE(n,table[1][1]),reset});}
DEFINE_CONFIGURE(0,BBK_DICT_TEXT_ROM(contemporary_file),0)
DEFINE_CONFIGURE(1,BBK_PLAYER_SHARED_TEXT(bilingual_file),0)
DEFINE_CONFIGURE(2,BBK_DICT_TEXT_ROM(longman_file),0)
DEFINE_CONFIGURE(3,BBK_DICT_TEXT_ROM(english_chinese_file),0)
DEFINE_CONFIGURE(4,BBK_DICT_TEXT_ROM(modern_chinese_file),0)
DEFINE_CONFIGURE(5,BBK_DICT_FILES_ROM(idiom_file),0)
DEFINE_CONFIGURE(6,BBK_DICT_TEXT_ROM(phrase_file),0)
DEFINE_CONFIGURE(7,BBK_DICT_TEXT_ROM(new_words_file),0)
DEFINE_CONFIGURE(8,BBK_DICT_TEXT_ROM(chinese_english_file),0)
DEFINE_CONFIGURE(9,BBK_PLAYER_SHARED_TEXT(classic_file),1)
#undef DEFINE_CONFIGURE


__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_0")))
__typeof__(native_dictionary_cache_0) native_dictionary_cache_0;

__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_1")))
__typeof__(native_dictionary_cache_1) native_dictionary_cache_1;

__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_2")))
__typeof__(native_dictionary_cache_2) native_dictionary_cache_2;

__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_3")))
__typeof__(native_dictionary_cache_3) native_dictionary_cache_3;

__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_4")))
__typeof__(native_dictionary_cache_4) native_dictionary_cache_4;

__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_5")))
__typeof__(native_dictionary_cache_5) native_dictionary_cache_5;

__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_6")))
__typeof__(native_dictionary_cache_6) native_dictionary_cache_6;

__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_7")))
__typeof__(native_dictionary_cache_7) native_dictionary_cache_7;

__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_8")))
__typeof__(native_dictionary_cache_8) native_dictionary_cache_8;

__attribute__((used,aligned(4),section(".bss.native_dictionary_cache_9")))
__typeof__(native_dictionary_cache_9) native_dictionary_cache_9;
