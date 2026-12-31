/* Full original shared configuration/source suppliers. No format inference,
 * default success, old-body call or added cleanup is introduced. */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_file_header_ram.h"
#include "native_dictionary_decoder_ram.h"
#include "native_dictionary_source_ram.h"
#include "native_dictionary_reader_state.h"
#include "native_dictionary_configure.h"
#define DCONFIG_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define CW(a) (*(volatile unsigned *)(a))
#define CB(a) (*(volatile unsigned char *)(a))

DCONFIG_FN(native_dictionary_LoadConfiguration)
unsigned native_dictionary_LoadConfiguration(const char *name,native_dictionary_source_record *record,unsigned raw_subsource)
{
    unsigned subsource=(unsigned char)raw_subsource;
    volatile native_dictionary_source_record *out=record;
    struct {unsigned first,middle,last;unsigned short count,opaque14;} volatile local;
    local.last=0;local.middle=0;local.first=0;
    if(native_runtime_strcmp((unsigned)DICT_CONFIG_RAM.name,(unsigned)name)!=0){
        (void)native_runtime_strcpy((unsigned)DICT_CONFIG_RAM.name,(unsigned)name);
        unsigned old=DICT_CONFIG_RAM.file;
        if(old){(void)native_fs_fclose((struct u_FAT_FILE *)old);DICT_CONFIG_RAM.file=0;}
        unsigned opened=(unsigned)native_fs_fopen(name,(const char *)BBK_DICT_SEARCH_ROM(read_mode));
        DICT_CONFIG_RAM.file=opened;
        if(!opened)return 0;
        if(!DICT_CONFIG_RAM.table_a)DICT_CONFIG_RAM.table_a=native_runtime_malloc(BBK_DICT_TABLE_BYTES);
        if(!DICT_CONFIG_RAM.table_b){
            unsigned second=native_runtime_malloc(BBK_DICT_TABLE_BYTES);
            DICT_CONFIG_RAM.table_b=second;
            if(!second&&!DICT_CONFIG_RAM.table_a){
                (void)native_gui_MessageBox(0,(const signed char *)BBK_DICT_SEARCH_ROM(no_memory),(const signed char *)BBK_DICT_SEARCH_ROM(create_database),0);
                (void)native_fs_fclose((struct u_FAT_FILE *)DICT_CONFIG_RAM.file);
                return 0;
            }
        }
        (void)native_runtime_memset(DICT_CONFIG_RAM.table_a,0,BBK_DICT_TABLE_BYTES);
        (void)native_runtime_memset(DICT_CONFIG_RAM.table_b,0,BBK_DICT_TABLE_BYTES);
        (void)native_fs_fread((void *)BBK_DICT_HEADER_AT(first),sizeof(native_dictionary_headers.first),1,(struct u_FAT_FILE *)DICT_CONFIG_RAM.file);
        (void)native_fs_fread((void *)BBK_DICT_HEADER_AT(index),BBK_DICT_HEADER_BYTES,1,(struct u_FAT_FILE *)DICT_CONFIG_RAM.file);
    }else{
        (void)native_runtime_memset(DICT_CONFIG_RAM.table_a,0,BBK_DICT_TABLE_BYTES);
        (void)native_runtime_memset(DICT_CONFIG_RAM.table_b,0,BBK_DICT_TABLE_BYTES);
    }
    if(subsource>13){
        (void)native_fs_fclose((struct u_FAT_FILE *)DICT_CONFIG_RAM.file);
        return 0;
    }
    /* Exact file-header word addresses proved separately for all14 cases.
     * This is data, not a native jump table or an instruction interpreter. */
    static const unsigned section_word[14]={
        BBK_DICT_HEADER_AT(index.section_offsets[0]), BBK_DICT_HEADER_AT(index.section_offsets[2]),
        BBK_DICT_HEADER_AT(index.section_offsets[1]), BBK_DICT_HEADER_AT(index.section_offsets[3]),
        BBK_DICT_HEADER_AT(index.section_offsets[5]), BBK_DICT_HEADER_AT(index.section_offsets[6]),
        BBK_DICT_HEADER_AT(index.section_offsets[7]), BBK_DICT_HEADER_AT(index.section_offsets[8]),
        BBK_DICT_HEADER_AT(index.section_offsets[9]), BBK_DICT_HEADER_AT(index.section_offsets[13]),
        BBK_DICT_HEADER_AT(index.section_offsets[14]),BBK_DICT_HEADER_AT(index.section_offsets[15]),
        BBK_DICT_HEADER_AT(index.section_offsets[11]),BBK_DICT_HEADER_AT(index.section_offsets[12])};
    unsigned field=section_word[subsource];
    struct u_FAT_FILE *file=(struct u_FAT_FILE *)DICT_CONFIG_RAM.file;
    unsigned position=CW(field);
    (void)native_fs_fseek(file,(long)position,0);
    (void)native_fs_fread((void *)&local.first,4,1,(struct u_FAT_FILE *)DICT_CONFIG_RAM.file);
    (void)native_fs_fread((void *)&local.middle,4,1,(struct u_FAT_FILE *)DICT_CONFIG_RAM.file);
    (void)native_fs_fread((void *)&local.last,4,1,(struct u_FAT_FILE *)DICT_CONFIG_RAM.file);
    position=CW(field);position+=local.first;
    file=(struct u_FAT_FILE *)DICT_CONFIG_RAM.file;
    (void)native_fs_fseek(file,(long)position,0);
    /* Count is intentionally uninitialized until this actual2B read. */
    (void)native_fs_fread((void *)&local.count,2,1,(struct u_FAT_FILE *)DICT_CONFIG_RAM.file);
    unsigned bytes=(unsigned)local.count*2u;
    unsigned destination=DICT_CONFIG_RAM.table_a;
    file=(struct u_FAT_FILE *)DICT_CONFIG_RAM.file;
    (void)native_fs_fread((void *)destination,bytes,1,file);
    bytes=(unsigned)local.count*2u;
    destination=DICT_CONFIG_RAM.table_b;
    file=(struct u_FAT_FILE *)DICT_CONFIG_RAM.file;
    (void)native_fs_fread((void *)destination,bytes,1,file);
    unsigned base=CW(field);
    unsigned middle=local.middle;
    out->word0=base+middle;
    base=CW(field);
    unsigned last=local.last;
    out->word4=base+last;
    if(subsource==0){
        out->word32=0;
        unsigned used=middle+12u+CW(field)-local.first;
        out->word36=CW(BBK_DICT_HEADER_AT(index.section_offsets[1]))-used;
    }
    out->word32=0;
    unsigned count=local.count;
    out->count_a_raw=(unsigned short)count;
    out->table_a=DICT_CONFIG_RAM.table_a;
    out->count_b_raw=(unsigned short)count;
    out->table_b=DICT_CONFIG_RAM.table_b;
    out->word24=CW(BBK_DICT_HEADER_AT(index.entry_count));
    out->file_name=name;
    return 1;
}

static __attribute__((always_inline)) inline void publish_source(const native_dictionary_source_record *record)
{
    const volatile native_dictionary_source_record *source=record;
    DICT_READER.index_start=source->word0;
    DICT_READER.text_start=source->word4;
    DICT_BRANCHES.zero=source->table_a;
    DICT_BRANCHES.one=source->table_b;
    DICT_READER.entry_count.word=source->word24;
    DICT_READER.field_04=0;
    DICT_INPUT.index_offset=source->word32;
    DICT_SOURCE_RAM.index_read=0;
    DICT_LOOKUP.field_8c=0;
}

DCONFIG_FN(native_dictionary_ActivateSource)
int native_dictionary_ActivateSource(const native_dictionary_source_record *record)
{
    const volatile native_dictionary_source_record *source=record;
    publish_source(record);
    if(*(const volatile signed char *)source->file_name==0)return 0;
    if(native_runtime_strcmp((unsigned)DICT_SOURCE_RAM.name,(unsigned)source->file_name)==0){
        if(DICT_SOURCE_RAM.file)return 1;
    }else{
        unsigned old=DICT_SOURCE_RAM.file;
        if(old){(void)native_fs_fclose((struct u_FAT_FILE *)old);DICT_SOURCE_RAM.file=0;}
    }
    unsigned opened=(unsigned)native_fs_fopen(source->file_name,(const char *)BBK_DICT_CONFIG_ROM(binary_mode));
    DICT_SOURCE_RAM.file=opened;
    if(!opened)return 0;
    (void)native_runtime_strcpy((unsigned)DICT_SOURCE_RAM.name,(unsigned)source->file_name);
    (void)native_fs_fseek((struct u_FAT_FILE *)DICT_SOURCE_RAM.file,0,2);
    DICT_READER.file_end=(unsigned)native_fs_ftell((struct u_FAT_FILE *)DICT_SOURCE_RAM.file);
    return 1;
}

DCONFIG_FN(native_dictionary_ActivateBufferedSource)
int native_dictionary_ActivateBufferedSource(const native_dictionary_source_record *record,unsigned raw_capacity)
{
    const volatile native_dictionary_source_record *source=record;
    publish_source(record);
    DICT_RANGE.field_10=0xffffffffu;
    if(*(const volatile signed char *)source->file_name==0)return 0;
    if(native_runtime_strcmp((unsigned)DICT_SOURCE_RAM.name,(unsigned)source->file_name)!=0){
        unsigned old=DICT_SOURCE_RAM.file;
        if(old){(void)native_fs_fclose((struct u_FAT_FILE *)old);DICT_SOURCE_RAM.file=0;}
    }
    if(!DICT_SOURCE_RAM.file){
        unsigned file=(unsigned)native_fs_fopen(source->file_name,(const char *)BBK_DICT_CONFIG_ROM(binary_mode));
        DICT_SOURCE_RAM.file=file;
        if(!file){(void)native_dictionary_ErrorMessage((const char *)BBK_DICT_CONFIG_ROM(file_missing));return 0;}
        (void)native_runtime_strcpy((unsigned)DICT_SOURCE_RAM.name,(unsigned)source->file_name);
        (void)native_fs_fseek((struct u_FAT_FILE *)DICT_SOURCE_RAM.file,0,2);
        DICT_READER.file_end=(unsigned)native_fs_ftell((struct u_FAT_FILE *)DICT_SOURCE_RAM.file);
    }
    unsigned fill=DICT_LOOKUP.cached_data;
    if(fill)return 1;
    char message[200];
    (void)native_runtime_memset((unsigned)message,fill,200);
    unsigned capacity=raw_capacity;
    if(capacity==0)capacity=0x2800u; /* Exact original default, not a repair. */
    unsigned allocation=native_runtime_malloc(capacity);
    DICT_LOOKUP.cached_data=allocation;
    if(!allocation){
        (void)native_runtime_memset((unsigned)message,allocation,200);
        (void)native_runtime_sprintf(message,(const char *)BBK_DICT_CONFIG_ROM(memory_error),capacity);
        (void)native_gui_MessageBox((int)allocation,(const signed char *)message,(const signed char *)BBK_DICT_CONFIG_ROM(hint_title),allocation);
        /* Original continues with null destination. Unsafe OPEN runtime domain. */
    }
    unsigned position=DICT_READER.index_start;
    unsigned chunks=native_runtime_map_divide(capacity,0x5000u);
    unsigned destination=DICT_LOOKUP.cached_data;
    for(unsigned index=0;(int)index<(int)chunks;++index){
        (void)native_fs_abs_read((void *)destination,position,0x5000u,(struct u_FAT_FILE *)DICT_SOURCE_RAM.file);
        position+=0x5000u;destination+=0x5000u;
    }
    unsigned consumed=chunks*0x5000u;
    (void)native_fs_abs_read((void *)destination,position,capacity-consumed,(struct u_FAT_FILE *)DICT_SOURCE_RAM.file);
    return 1;
}

__attribute__((used,aligned(4),section(".bss.native_dictionary_reader_state")))
volatile NativeDictionaryReaderState native_dictionary_reader_state;

__attribute__((used,aligned(4),section(".bss.native_dictionary_configuration_ram")))
__typeof__(native_dictionary_configuration_ram) native_dictionary_configuration_ram;
_Static_assert(sizeof(native_dictionary_configuration_ram)==532,"native_dictionary_configuration_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_source_ram")))
__typeof__(native_dictionary_source_ram) native_dictionary_source_ram;
_Static_assert(sizeof(native_dictionary_source_ram)==540,"native_dictionary_source_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_range_ram")))
__typeof__(native_dictionary_range_ram) native_dictionary_range_ram;
_Static_assert(sizeof(native_dictionary_range_ram)==20,"native_dictionary_range_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_history")))
__typeof__(native_dictionary_history) native_dictionary_history;
_Static_assert(sizeof(native_dictionary_history)==1391,"native_dictionary_history extent");

__attribute__((used,aligned(2),section(".bss.native_dictionary_symbol_ram")))
__typeof__(native_dictionary_symbol_ram) native_dictionary_symbol_ram;
_Static_assert(sizeof(native_dictionary_symbol_ram)==2,"native_dictionary_symbol_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_input_ram")))
__typeof__(native_dictionary_input_ram) native_dictionary_input_ram;
_Static_assert(sizeof(native_dictionary_input_ram)==8,"native_dictionary_input_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_packed_index")))
__typeof__(native_dictionary_packed_index) native_dictionary_packed_index;
_Static_assert(sizeof(native_dictionary_packed_index)==2268,"native_dictionary_packed_index extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_lookup_ram")))
__typeof__(native_dictionary_lookup_ram) native_dictionary_lookup_ram;
_Static_assert(sizeof(native_dictionary_lookup_ram)==148,"native_dictionary_lookup_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_branches_ram")))
__typeof__(native_dictionary_branches_ram) native_dictionary_branches_ram;
_Static_assert(sizeof(native_dictionary_branches_ram)==8,"native_dictionary_branches_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_text_block")))
__typeof__(native_dictionary_text_block) native_dictionary_text_block;
_Static_assert(sizeof(native_dictionary_text_block)==20480,"native_dictionary_text_block extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_query_address")))
__typeof__(native_dictionary_query_address) native_dictionary_query_address;
_Static_assert(sizeof(native_dictionary_query_address)==4,"native_dictionary_query_address extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_headers")))
__typeof__(native_dictionary_headers) native_dictionary_headers;
