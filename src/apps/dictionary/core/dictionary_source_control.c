#include "native_dictionary_event_ram.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_source_control.h"
#define SOURCE_BYTE(at) (*(volatile unsigned char *)(at))
#define SOURCE_WORD(at) (*(volatile unsigned *)(at))
#define SOURCE_FN(name) __attribute__((section(".c_" #name),noinline))

SOURCE_FN(native_dictionary_ConfigureSource)
unsigned native_dictionary_ConfigureSource(const char *unused_name,unsigned raw_kind,unsigned raw_subsource)
{
    unsigned char kind=(unsigned char)raw_kind;
    unsigned char subsource=(unsigned char)raw_subsource;
    (void)unused_name;
    if(kind<=9){
        unsigned char output;
        native_dictionary_configure_methods[kind](subsource,&output);
        unsigned status=*(volatile unsigned char *)&output;
        if(status)return status;
        SOURCE_BYTE(BBK_DICT_ACTIVE_SUBSOURCE)=subsource;
        return *(volatile unsigned char *)&output;
    }
    if(subsource>1)return 0;
    const native_dictionary_source_record *record=
        (const native_dictionary_source_record *)(BBK_DICT_EXTERNAL(records)+sizeof(native_dictionary_source_record)*subsource);
    if(SOURCE_BYTE(BBK_DICT_ROWS_ADDR(buffered))==0)
        native_dictionary_ActivateSource(record);
    else
        native_dictionary_ActivateBufferedSource(record,SOURCE_WORD(BBK_DICT_EXTERNAL(capacity)));
    SOURCE_BYTE(BBK_DICT_ACTIVE_SUBSOURCE)=subsource;
    return 1;
}

SOURCE_FN(native_dictionary_SourceName)
const char *native_dictionary_SourceName(unsigned raw_kind)
{
    unsigned char kind=(unsigned char)raw_kind;
    if(kind>9)return (const char *)BBK_DICT_EXTERNAL(signature);
    return ((const char * const volatile *)BBK_DICT_NAMES_RAM(source_labels))[kind];
}
